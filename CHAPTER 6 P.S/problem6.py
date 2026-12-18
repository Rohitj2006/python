m1 = int(input("Enter the marks: "))
m2 = int(input("Enter the marks: "))
m3 = int(input("Enter the marks: "))
m4 = int(input("Enter the marks: "))
m5 = int(input("Enter the marks: "))

total = (100*(m1+m2+m3+m4+m5)/500)

if(total>90 and total<=100):
    print("Ex",total)
elif(total>80 and total<=90):
    print("A",total)
elif(total>70 and total<=80):
    print("B",total)
elif(total>60 and total<=70):
    print("C",total)
elif(total>50 and total<=60):
    print("D",total)
elif(total>50):
    print("F",total)
else:
    print("Fail",total)