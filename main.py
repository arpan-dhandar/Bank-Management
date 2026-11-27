
import json
import random
import string
from pathlib import Path


class Bank:

    database = 'data.json'
    data = []

    try:
        if Path(database).exists():
            with open(database, 'r') as fs:
                content = fs.read()

                if content:
                    data = json.loads(content)
                else:
                    data = []
        else:
            print("No such file exists")

    except Exception as err:
        print(f"An exception occurred: {err}")

    @staticmethod
    def update():
        with open(Bank.database, 'w') as fs:
            fs.write(json.dumps(Bank.data))

    def createAccount(self):

        info = {
            "name": input("Enter your name :- "),
            "age": int(input("Enter your age :- ")),
            "email": input("Enter your email :- "),
            "pin": int(input("Enter your 4 digit pin :- ")),
            "accountNo": 1234,
            "balance": 0
        }

        if info['age'] < 18 or len(str(info['pin'])) != 4:
            print("Sorry, you cannot create your account")

        else:
            print("Account has been created successfully")

            for i in info:
                print(f"{i} : {info[i]}")

            print("Please note down your account number")

            Bank.data.append(info)
            Bank.update()


user = Bank()

print("Press 1 for creating account")
print("Press 2 for depositing the money")
print("Press 3 for withdrawing the money")
print("Press 4 for details")
print("Press 5 for updating the details")
print("Press 6 for deleting your account")

check = int(input("Tell your response :- "))

if check == 1:
    user.createAccount()
