n = int(input("Enter the no whose factorial you want : "))
def fact(n):
    if(n==0 or n==1):
        return 1
    else :
        return n*fact(n-1)

print(f"the factorial of {n} is {fact(n)}")