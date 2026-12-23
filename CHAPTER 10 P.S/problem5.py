from random import randint
class Train:
    def book(self ,trainNo , From , to):
        print(f"TICKET IS BOOKED IN TRAIN NO: {trainNo} from {From} to {to}")
    def getStatus(self , trainNo):
        print(f"This Train is running ")
    def getFare(self ,trainNo , From , to):
         print(f"TICKET IS BOOKED IN TRAIN NO: {trainNo} from {From} to {to} is {randint(222, 55555)}")

        