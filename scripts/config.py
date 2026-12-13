from sqlalchemy import create_engine , URL
from getpass import getpass
#setting up database info

user =getpass("Enter your username: ")
password = getpass("Enter your password:  ")
host = "localhost"
port = 3306
database = 'datawarehouse'

# connecting sqlalchemy and mysql

url = URL.create(
    drivername = 'mysql+pymysql',
    username = user,
    password = password,
    host = host,
    port = port,
    database = database
)

engine = create_engine(url)
print('MySQL Connection Successful')

