import json
import random
import string
from pathlib import Path


class Bank:

    database = 'data.json'
    data = []

    try:
        if Path(database).exists():
            with open(database) as fs:
                data = json.loads(fs.read())
        else:
            print("no such file exist")                  
    except Exception as err:
        print(f"an exception occured as {err}")


    def createAccount(self):
        data = {
            "name": input("Enter your name :- "),
            "age": int(input("Enter your age :- ")),
            "email": input("Enter you email :- "),
            "pin": int(input("Enter your pin :- ")),
            "accountNo": 1234,
            "balance": 0
        }




user = Bank()

print("press 1 for creating account")
print("press 2 for Deposting the money")
print("press 3 for withdrawing the money")
print("press 4 for details")
print("press 5 for updating the details")
print("press 6 for deleting your account")

check = int(input("tell your response :- "))

if check == 1:
    user.createAccount()