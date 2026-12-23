class Employee:
    
    companey_name = "Google"
    languages = "Java & python" # this is an class attributes
    salary = "1200000"

harry = Employee()
print(harry.salary , harry.languages )

zoro = Employee()
zoro.name = "Ronoroa zoro" # this is an object attributes
print( zoro.name ,zoro.salary , zoro.languages )

# Here name is object attribute and salary and language are class 
# attributes as they directly belong to the class