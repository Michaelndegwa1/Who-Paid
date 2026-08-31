from django.shortcuts import render, redirect
from django.contrib import messages
from django.views import View
from .models import UploadedPDF, Transaction
from django.core.paginator import Paginator
from .forms import PDFUploadForm, DateFilterForm, SenderFilterForm
from .utils import (
    extract_text_from_pdf,
    parse_received_transactions,
    save_transactions_to_db,
    get_transactions_df,
    get_overview_stats,
    get_growth_data,
    get_top_senders_data,
    get_monthly_data
)
import json
import io
import pandas as pd
from django.http import HttpResponse, JsonResponse


class UploadPDFView(View):
    """Handle PDF upload and processing"""
    
    def get(self, request):
        form = PDFUploadForm()
        uploaded_pdfs = UploadedPDF.objects.all()[:10]
        return render(request, 'analyzer/upload.html', {
            'form': form,
            'uploaded_pdfs': uploaded_pdfs
        })
    
    def post(self, request):
        form = PDFUploadForm(request.POST, request.FILES)
        
        if form.is_valid():
            password = form.cleaned_data.get('password')
            pdf_instance = form.save(commit=False)
            
            if request.user.is_authenticated:
                pdf_instance.user = request.user
            
            pdf_instance.save()
            
            # Extract and parse PDF
            text, error = extract_text_from_pdf(pdf_instance.file, password)
            
            if error:
                messages.error(request, error)
                pdf_instance.delete()
                return redirect('analyzer:upload')
            
            # Parse transactions
            transactions = parse_received_transactions(text)
            
            if not transactions:
                messages.warning(request, 'No received transactions found in the PDF.')
                pdf_instance.delete()
                return redirect('analyzer:upload')
            
            # Save to database
            save_transactions_to_db(pdf_instance, transactions)
            
            # Store PDF ID in session
            request.session['current_pdf_id'] = pdf_instance.id
            # Store a short preview of extracted text in session for Raw Data page
            try:
                request.session['pdf_text_preview'] = text[:3000] if isinstance(text, str) else ''
            except Exception:
                request.session['pdf_text_preview'] = ''
            
            messages.success(request, f'Successfully processed {len(transactions)} transactions!')
            return redirect('analyzer:overview')
        
        messages.error(request, 'Invalid form submission.')
        return redirect('analyzer:upload')


class OverviewView(View):
    """Display overview dashboard with statistics and charts"""
    
    def get(self, request):
        pdf_id = request.session.get('current_pdf_id')
        
        if not pdf_id:
            messages.info(request, 'Please upload a PDF first.')
            return redirect('analyzer:upload')
        
        # Get date filters
        date_form = DateFilterForm(request.GET)
        start_date = None
        end_date = None
        
        if date_form.is_valid():
            start_date = date_form.cleaned_data.get('start_date')
            end_date = date_form.cleaned_data.get('end_date')
        
        # Get transactions data
        df = get_transactions_df(pdf_id, start_date, end_date)
        
        if df.empty:
            messages.warning(request, 'No transactions found for the selected date range.')
            stats = get_overview_stats(df)
            return render(request, 'analyzer/overview.html', {
                'stats': stats,
                'date_form': date_form
            })
        
        # Calculate statistics
        stats = get_overview_stats(df)
        
        # Prepare chart data
        growth_data = get_growth_data(df)
        top_senders = get_top_senders_data(df)
        monthly_data = get_monthly_data(df)
        
        context = {
            'stats': stats,
            'growth_data': json.dumps(growth_data),
            'top_senders': json.dumps(top_senders),
            'monthly_data': json.dumps(monthly_data),
            'date_form': date_form,
            'date_range': {
                'min': df['Date'].min().strftime('%Y-%m-%d'),
                'max': df['Date'].max().strftime('%Y-%m-%d')
            }
        }
        
        return render(request, 'analyzer/overview.html', context)


class FilterSenderView(View):
    """Filter and display transactions by sender"""
    
    def get(self, request):
        pdf_id = request.session.get('current_pdf_id')
        
        if not pdf_id:
            messages.info(request, 'Please upload a PDF first.')
            return redirect('analyzer:upload')
        
        form = SenderFilterForm(request.GET)
        context = {'form': form}
        
        if form.is_valid() and form.cleaned_data.get('sender_name'):
            sender_name = form.cleaned_data['sender_name']
            
            # Get all transactions for this PDF
            df = get_transactions_df(pdf_id)
            
            # Filter by sender name
            filtered_df = df[df['Name'].str.contains(sender_name, case=False, na=False)]
            
            if filtered_df.empty:
                messages.info(request, f'No transactions found for "{sender_name}".')
            else:
                # Calculate statistics
                total_amount = filtered_df['Amount'].sum()
                transaction_count = len(filtered_df)
                
                # Prepare time series data
                sender_series = filtered_df.groupby(filtered_df['Date'].dt.date)['Amount'].sum().reset_index()
                time_series_data = [
                    {'date': str(row['Date']), 'amount': float(row['Amount'])}
                    for _, row in sender_series.iterrows()
                ]
                
                # Monthly share data (avoid SettingWithCopy by working on a new frame)
                monthly_df = filtered_df.copy()
                monthly_df['Month'] = monthly_df['Date'].dt.to_period('M').astype(str)
                month_share = monthly_df.groupby('Month')['Amount'].sum().reset_index()
                monthly_share_data = [
                    {'month': row['Month'], 'amount': float(row['Amount'])}
                    for _, row in month_share.iterrows()
                ]
                
                # Convert DataFrame to list of dicts for template
                transactions = filtered_df.to_dict('records')
                
                context.update({
                    'sender_name': sender_name,
                    'total_amount': total_amount,
                    'transaction_count': transaction_count,
                    'transactions': transactions,
                    'time_series_data': json.dumps(time_series_data),
                    'monthly_share_data': json.dumps(monthly_share_data)
                })
        
        return render(request, 'analyzer/filter_sender.html', context)


class FilterSenderExportExcelView(View):
    def get(self, request):
        pdf_id = request.session.get('current_pdf_id')
        sender_name = request.GET.get('sender_name', '')
        if not pdf_id or not sender_name:
            messages.error(request, 'Missing PDF or sender.')
            return redirect('analyzer:filter_sender')

        df = get_transactions_df(pdf_id)
        filtered_df = df[df['Name'].str.contains(sender_name, case=False, na=False)]
        if filtered_df.empty:
            messages.info(request, f'No transactions for "{sender_name}".')
            return redirect('analyzer:filter_sender')

        output = io.BytesIO()
        try:
            # Prefer openpyxl (commonly available); fallback to xlsxwriter if present
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                filtered_df.to_excel(writer, index=False, sheet_name='Transactions')
            output.seek(0)
            response = HttpResponse(
                output.read(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{sender_name}_transactions.xlsx"'
            return response
        except Exception:
            # Fallback to CSV if Excel writer engine not available
            csv_bytes = filtered_df.to_csv(index=False).encode('utf-8')
            response = HttpResponse(csv_bytes, content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="{sender_name}_transactions.csv"'
            return response


class FilterSenderExportPDFView(View):
    def get(self, request):
        pdf_id = request.session.get('current_pdf_id')
        sender_name = request.GET.get('sender_name', '')
        if not pdf_id or not sender_name:
            messages.error(request, 'Missing PDF or sender.')
            return redirect('analyzer:filter_sender')

        df = get_transactions_df(pdf_id)
        filtered_df = df[df['Name'].str.contains(sender_name, case=False, na=False)]
        if filtered_df.empty:
            messages.info(request, f'No transactions for "{sender_name}".')
            return redirect('analyzer:filter_sender')

        # Try real PDF with reportlab; fallback to CSV if library missing
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4)
            styles = getSampleStyleSheet()
            elements = []

            title = Paragraph(f"Transactions for {sender_name}", styles['Heading2'])
            elements.append(title)
            elements.append(Spacer(1, 12))

            data = [["Date", "Name", "Amount (Ksh)"]]
            for _, row in filtered_df.iterrows():
                data.append([row['Date'].strftime('%Y-%m-%d'), row['Name'], f"{float(row['Amount']):,.2f}"])

            table = Table(data, repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.black),
                ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                ('GRID', (0,0), (-1,-1), 0.25, colors.grey),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.whitesmoke, colors.lightyellow]),
            ]))
            elements.append(table)

            doc.build(elements)
            pdf_bytes = buffer.getvalue()
            buffer.close()

            response = HttpResponse(pdf_bytes, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{sender_name}_transactions.pdf"'
            return response
        except Exception:
            # Fallback: CSV so the user still gets a file
            csv_bytes = filtered_df.to_csv(index=False).encode('utf-8')
            response = HttpResponse(csv_bytes, content_type='text/csv; charset=utf-8')
            response['Content-Disposition'] = f'attachment; filename="{sender_name}_transactions.csv"'
            return response


class RawDataView(View):
    """Display raw transaction data"""
    
    def get(self, request):
        pdf_id = request.session.get('current_pdf_id')
        
        if not pdf_id:
            messages.info(request, 'Please upload a PDF first.')
            return redirect('analyzer:upload')
        
        # Get all transactions with pagination
        qs = Transaction.objects.filter(pdf_id=pdf_id).order_by('-date')
        paginator = Paginator(qs, 20)
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Get PDF instance
        pdf_instance = UploadedPDF.objects.get(id=pdf_id)
        
        context = {
            'transactions': page_obj.object_list,
            'pdf_instance': pdf_instance,
            'total_transactions': qs.count(),
            'page_obj': page_obj,
            'pdf_text_preview': request.session.get('pdf_text_preview', ''),
        }
        
        return render(request, 'analyzer/raw_data.html', context)


class DeleteUploadView(View):
    """Delete an upload and its transactions"""
    def post(self, request, pdf_id):
        try:
            pdf = UploadedPDF.objects.get(id=pdf_id)
        except UploadedPDF.DoesNotExist:
            messages.error(request, 'Upload not found.')
            return redirect('analyzer:upload')

        # Clear session if pointing to this PDF
        if request.session.get('current_pdf_id') == pdf.id:
            del request.session['current_pdf_id']

        # Transactions are cascade deleted by FK
        pdf.file.delete(save=False)
        pdf.delete()
        messages.success(request, 'Upload deleted.')
        return redirect('analyzer:upload')


def health_check(request):
    """Simple health check endpoint for AWS"""
    return JsonResponse({
        'status': 'healthy',
        'message': 'MPesa Analyzer is running',
        'version': '1.0.0'
    })
