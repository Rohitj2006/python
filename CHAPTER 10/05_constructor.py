class Employee:
    
    companey_name = "Google"
    languages = "python" # this is an class attributes
    salary = "1200000"

    def __init__(self): #dunder method is called automatically 
        print("I am creating an object")

    def getInfo(self):
       print(f"The language is {self.languages} . The salary is {self.salary}")
harry = Employee( )
harry.languages = "java" # this is an instance attribute
harry.getInfo()
