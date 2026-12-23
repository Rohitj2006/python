class Employee:
    
    companey_name = "Google"
    languages = "python" # this is an class attributes
    salary = "1200000"
    @staticmethod
    def getInfo():
       print("GOOD MORNING")
harry = Employee()
harry.languages = "java" # this is an instance attribute
harry.getInfo()
