n = int (input ("enter the no : "))
def table(n):
    for i in range(1,11):
        print(f"{n} X {i} = {n*i}")
        
print(table(n))
