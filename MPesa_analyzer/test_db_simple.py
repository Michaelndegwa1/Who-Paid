#!/usr/bin/env python3
"""
Simple test script to connect to RDS PostgreSQL database
"""
import psycopg2
import sys

def test_connection():
    """Test connection to RDS database"""
    
    # Database connection parameters (from your settings)
    host = "database-1.cl2q06kwebz3.eu-north-1.rds.amazonaws.com"
    port = 5432
    database = "postgres"
    username = "postgres"
    password = "Mike0743631745"  # From your settings file
    
    try:
        # Create connection
        print(f"Connecting to {host}:{port}...")
        connection = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=username,
            password=password,
            sslmode='require'
        )
        
        # Test connection
        cursor = connection.cursor()
        cursor.execute("SELECT version();")
        version = cursor.fetchone()
        print(f"✅ Connection successful!")
        print(f"PostgreSQL version: {version[0]}")
        
        # List databases
        cursor.execute("SELECT datname FROM pg_database;")
        databases = cursor.fetchall()
        print(f"Available databases: {[db[0] for db in databases]}")
        
        # Close connection
        cursor.close()
        connection.close()
        print("✅ Connection closed successfully")
        
    except psycopg2.Error as e:
        print(f"❌ Database connection failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("Testing RDS PostgreSQL Connection...")
    print("=" * 50)
    success = test_connection()
    if success:
        print("\n🎉 Database connection test passed!")
    else:
        print("\n💥 Database connection test failed!")
        sys.exit(1)

