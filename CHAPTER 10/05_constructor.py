class Employee:
    
    companey_name = "Google"
    language = "python" # this is an class attributes
    salary = "1200000"

    def __init__(self , name , salary , language): #dunder method is called automatically 
        self.name = name
        self.
        print("I am creating an object")

    def getInfo(self):
       print(f"The language is {self.language} . The salary is {self.salary}")
harry = Employee( "Rohit" , 3000000 , "java")
