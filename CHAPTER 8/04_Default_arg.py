def goodDay(name , ending="Thank you"):
       print(f"Good day, {name}")
       print(ending) # if ending is not given it will choose thank you by default

goodDay("Rohit" , "Good morning")
print()


def goodDay(name = "stranger" , ending="Thank you"):
       print(f"Good day, {name}") #if name  is not given it will choose stranger by default

       print(ending)

goodDay()
print()
