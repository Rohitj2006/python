class demo:
    a = 4

o = demo()
print(o.a)# Prints the class attribute becoz instance attribute is not present

o.a = 0 #Instence attribut 
print(o.a)
print(demo.a)
