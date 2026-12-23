from random import randint
class Train:
    def __init__(self , trainNo):
        self.trainNo = trainNo
    def book(self ,trainNo , From , to):
        print(f"TICKET IS BOOKED IN TRAIN NO: {trainNo} from {From} to {to}")
    def getStatus(self , trainNo):
        print(f"This Train , Train no {trainNo} is running on time")
    def getFare(self ,trainNo , From , to):
         print(f"TICKET IS BOOKED IN TRAIN NO: {trainNo} from {From} to {to} is {randint(222, 55555)}")

t = Train(1233)
t.book("Damoh", "rajasthan")
t.getStatus()
t.getFare("Damoh", "rajasthan")