Maths = int(input("Enter your Maths marks : "))
Physics = int(input("Enter your Physics marks : "))
Chemistry = int(input("Enter your Chemistry marks : "))

Total = ((Maths+Chemistry+Physics)/300)*100

if(Total<40):
    print("Better luck next time :(",Total)

    
if(Maths<=33):
    print("YOU are fail in Maths ", Maths)

elif(Chemistry<=33):
    print("YOU are fail in Chemistry ", Chemistry)

elif(Physics<=33):
    print("YOU are fail in Physics ", Physics)

else:
    print("You are pass :) ",Total)
    