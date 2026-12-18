a = int(input("Enter the age : "))

if(a%2 == 0):
    print("EVEN")

if(a>= 18):
    print("You are an Adult")
    print("Good for you")

elif(a<0):
    print("Invalid age")

elif(a==0):
    print("0 is not a valid age :( ")

else:
    print("You are below the age of concent")

print("End of program")