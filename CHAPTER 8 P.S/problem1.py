a = int(input("Enter the no : "))
b = int(input("Enter the no : "))
c = int(input("Enter the no : "))
def greatest():
    if(a>b and a>c):
        print("a is greatest")
    elif(b>c and b >a):
        print("b is greatest")
    else:
        print("c is greatest")

greatest()