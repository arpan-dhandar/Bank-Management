import json
import random
import string
from pathlib import Path


class Bank:
    def createAccount(self):
        pass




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