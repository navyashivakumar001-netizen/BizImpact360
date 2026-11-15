import sys, os
sys.path.append(os.getcwd())
from src.db.init_db import create_tables
create_tables()
from src.services.company_service import add_company, get_companies
add_company('TestCo', 'IT', 'Medium')
companies = get_companies()
print('Companies:', [dict(c) for c in companies])
