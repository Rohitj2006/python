n = int(input("Enter the no you want sum upto : "))
def sum(n):
    if (n==1):
        return 1
    else:
        return sum(n-1)+n

print(sum(n))