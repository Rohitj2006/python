n = int(input("Enter the value of n : "))
def pattern(n):
   if(n==0):
    return 
   print("*"*n)
   pattern(n-1)

pattern(n)