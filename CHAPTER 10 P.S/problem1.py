class programmer:
    Company = "Microsoft"

    def __init__(self , name , salary , id , date ):
        self.name = name
        self.salary = salary
        self.id = id
        self.date = date
p = programmer("harry" , 1200000 , 251189)
print(p.name,p)