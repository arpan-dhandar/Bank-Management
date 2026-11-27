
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

    @staticmethod
    def __update():
        with open(Bank.database,'w') as fs:
            fs.write(json.dumps(Bank.data))


    @classmethod
    def __accountgenrate(cls):
        alpha = random.choices(string.ascii_letters, k=3)
        num = random.choices(string.digits, k=3)
        spchar = random.choices("!@#$%&*~?", k=1)
        id = alpha + num + spchar
        random.shuffle(id)
        return "".join(id)



    def createAccount(self):
        info = {
            "name": input("Enter your name :- "),
            "age": int(input("Enter your age :- ")),
            "email": input("Enter you email :- "),
            "pin": input("Enter your 4 digit pin :- "),
            "accountNo": Bank.__accountgenrate(),
            "balance": 0
        }

        if info['age'] < 18 or len(str(info['pin'])) != 4:
            print("sorry you cannot create your account")
        else:
            print("Account has been created successfully")
            for i in info:
                print(f"{i} : {info[i]}")
            print("please note down your account number")
            Bank.data.append(info)
            Bank.__update()

    def depositmoney(self):
        accnumber = input("Enter your account number :- ")
        pin = input("Enter your pin :- ")

        userdata = [i for i in Bank.data if i['accountNo'] == accnumber and i['pin'] == pin]

        if not userdata:
            print("Sorry no account found!")
        else:
            amount = int(input("how much you want to deposit :- "))
            if amount > 100000 or amount < 0:
                print("Amount should be less than 100000")
            else:
                userdata[0]['balance'] += amount
                Bank.__update()
                print("Amount deposited successfully!")


    def withdrawmoney(self):
            accnumber = input("Enter your account number :- ")
            pin = input("Enter your pin :- ")
    
            userdata = [i for i in Bank.data if i['accountNo'] == accnumber and i['pin'] == pin]
    
            if not userdata:
                print("Sorry no account found!")
            else:
                amount = int(input("how much you want to withdraw :- "))
                if userdata[0]['balance'] < amount :
                    print("Insufficient balance!")
                else:
                    userdata[0]['balance'] -= amount
                    Bank.__update()
                    print("Amount withdrawn successfully!")

    def showdetails(self):
        accnumber = input("Enter your account number :- ")
        pin = input("Enter your pin :- ")

        userdata = [i for i in Bank.data if i['accountNo'] == accnumber and i['pin'] == pin]

        print("your information are \n\n\n")
        for i in userdata[0]:
            print(f"{i} : {userdata[0][i]}")

    def updatedetails(self):
        accnumber = input("Enter your account number :- ")
        pin = input("Enter your pin :- ")
        
        userdata = [i for i in Bank.data if i['accountNo'] == accnumber and i['pin'] == pin]

        if userdata == False:
            print("no such user found")

        else:
            print("You cannot change the age, account number, balance")
            print("Fill the details for change or leave it empty if no change")

            newdata = {
                "name": input("Enter new name :- "),
                "email": input("Enter new email :- "),
                "pin": input("Enter new pin :- ")
            }

            if newdata["name"] == "":
                newdata["name"] = userdata[0]['name']
            elif newdata["email"] == "":
                newdata["email"] = userdata[0]['email']
            elif newdata["pin"] == "":
                newdata["pin"] = userdata[0]['pin']
            newdata['age'] = userdata[0]['age']
            newdata['accountNo'] = userdata[0]['accountNo']
            newdata['balance'] = userdata[0]['balance']

            for i in newdata:
                if newdata[i] == userdata[0][i]:
                    continue
                else:
                    userdata[0][i] = newdata[i]
            Bank.__update()
            print("details updated successfully")

    def delete(self):
        accnumber = input("Enter your account number :- ")
        pin = input("Enter your pin :- ")
                
        userdata = [i for i in Bank.data if i['accountNo'] == accnumber and i['pin'] == pin]

        if userdata == False:
            print("sorry no such data exist ")
        else:
            check = input("press y if you actually want to delete the account or press n")
            if check == 'n' or check == "N":
                print("bypassed")
            else:
                index = Bank.data.index(userdata[0])
                Bank.data.pop(index)
                print("account deleted successfully ")
                Bank.__update()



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

elif check == 2:
    user.depositmoney()

elif check == 3:
    user.withdrawmoney()

elif check == 4:
    user.showdetails()

elif check == 5:
    user.updatedetails()