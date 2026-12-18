username = input("Enter the username: ")
if(len(username)<10):
    print('less than 10',len(username))
    
elif(len(username)==10):
    print('exatly',len(username))

else:
    print('greater than 10',len(username))
    