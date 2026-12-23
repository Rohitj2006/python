from random import randint
class Train:
    def __init__(self , trainNo):
        self.trainNo = trainNo
    def book(self , From , to):
        print(f"TICKET IS BOOKED IN TRAIN NO: {self.trainNo} from {From} to {to}")
    def getStatus(self ):
        print(f"This Train , Train no {self.trainNo} is running on time")
    def getFare(self  , From , to):
         print(f"TICKET IS BOOKED IN TRAIN NO: {trself.trainNo} from {From} to {to} is {randint(222, 55555)}")

t = Train(12399)
t.book("Dehli","Bangluru")
t.getStatus()
t.getFare("Delhi","Bangluru")