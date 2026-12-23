class demo:
    a = 4

o = demo()
print(o.a)# Prints the class attribute becoz instance attribute is not present

o.a = 0 #Instence attribut is set
print(o.a) #Prints the instence attribute becoz instance attribute is  present

print(demo.a) # prints the class attribute
