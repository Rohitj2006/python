a = int(input("Enter the no : "))
b = int(input("Enter the no : "))
c = int(input("Enter the no : "))
d = int(input("Enter the no : "))
if(a>b and a>c and a>d):
    print(a, "is greater")
elif(b>a and b>c and b>d):
    print(b, "is greater")
elif(c>a and c>b and c>d):
    print(c, "is greater")
elif(d>a and d>b and d>c):
    print(d, "is greater")
else:
    print("All Four are equal")
    