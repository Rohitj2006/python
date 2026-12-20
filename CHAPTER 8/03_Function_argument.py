def goodDay(name):
       print("Good day, " + name)

goodDay("Rohit")
print()

def goodDay(name , ending):
       print("Good day, " + name)
       print(ending)

n = input("Enter the name : ")
e = input("Enter the greeting : ")
goodDay(n , e)
print()


def goodDay(name , ending):
       print("Good day, " + name)
       print(ending)
       return "done"

n = input("Enter the name : ")
e = input("Enter the greeting : ")
a = goodDay(n , e)
print(a)