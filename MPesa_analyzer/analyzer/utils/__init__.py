import PyPDF2
import re
import pandas as pd
from datetime import datetime
from ..models import Transaction


def extract_text_from_pdf(pdf_file, password=None):
    """Extract text from password-protected PDF"""
    try:
        reader = PyPDF2.PdfReader(pdf_file)
        if reader.is_encrypted:
            if password:
                reader.decrypt(password)
            else:
                return None, "PDF is encrypted. Please provide password."
        
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text, None
    except Exception as e:
        return None, f"Error reading PDF: {str(e)}"


def parse_received_transactions(text):
    """Parse only received transactions using 'Completed' amount"""
    lines = text.split("\n")
    transactions = []
    i = 0

    while i < len(lines) - 4:
        line1, line2, line3, line4 = lines[i], lines[i+1], lines[i+2], lines[i+3]

        match = re.match(r"^[A-Z0-9]{10}\s+(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line1)
        if match and "Funds received from" in line1:
            date_str = match.group(1)

            # Merge name across multiple lines
            raw_name = f"{line2.strip()} {line3.strip()} {line4.strip()}"
            completed_match = re.search(r"Completed\s+([\d,]+\.\d{2})", raw_name)
            amount = float(completed_match.group(1).replace(",", "")) if completed_match else 0.0
            name = re.split(r"Completed\s+", raw_name)[0].strip()

            transactions.append({
                "date": datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S"),
                "name": name,
                "amount": amount
            })
            i += 4
        else:
            i += 1

    return transactions


def save_transactions_to_db(pdf_instance, transactions):
    """Save parsed transactions to database"""
    for trans in transactions:
        Transaction.objects.create(
            pdf=pdf_instance,
            date=trans['date'],
            sender_name=trans['name'],
            amount=trans['amount']
        )
    pdf_instance.is_processed = True
    pdf_instance.save()


def get_transactions_df(pdf_id, start_date=None, end_date=None):
    """Get transactions as pandas DataFrame with optional date filtering"""
    transactions = Transaction.objects.filter(pdf_id=pdf_id)
    
    if start_date:
        transactions = transactions.filter(date__gte=start_date)
    if end_date:
        transactions = transactions.filter(date__lte=end_date)
    
    data = list(transactions.values('date', 'sender_name', 'amount'))
    if not data:
        return pd.DataFrame()
    
    df = pd.DataFrame(data)
    df.columns = ['Date', 'Name', 'Amount']
    df['Date'] = pd.to_datetime(df['Date'])
    return df


def get_overview_stats(df):
    """Calculate overview statistics"""
    if df.empty:
        return {
            'total_received': 0,
            'total_transactions': 0,
            'avg_transaction': 0
        }
    
    return {
        'total_received': df['Amount'].sum(),
        'total_transactions': len(df),
        'avg_transaction': df['Amount'].mean()
    }


def get_growth_data(df):
    """Get cumulative growth data for time series"""
    if df.empty:
        return []
    
    df_daily = df.groupby(df['Date'].dt.date)['Amount'].sum().reset_index()
    df_daily['Cumulative'] = df_daily['Amount'].cumsum()
    
    return [
        {'date': str(row['Date']), 'cumulative': float(row['Cumulative'])}
        for _, row in df_daily.iterrows()
    ]


def get_top_senders_data(df, limit=8):
    """Get top senders data for pie chart"""
    if df.empty:
        return []
    
    top_senders = df.groupby('Name')['Amount'].sum().sort_values(ascending=False).head(limit)
    
    return [
        {'name': name, 'amount': float(amount)}
        for name, amount in top_senders.items()
    ]


def get_monthly_data(df):
    """Get monthly distribution data"""
    if df.empty:
        return []
    
    df['Month'] = df['Date'].dt.to_period('M').astype(str)
    monthly = df.groupby('Month')['Amount'].sum().reset_index()
    
    return [
        {'month': row['Month'], 'amount': float(row['Amount'])}
        for _, row in monthly.iterrows()
    ]


