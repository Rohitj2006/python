class calculator:
    def __init__(self , n ):
        self.n = n
    @staticmethod
    def GREET():
       print("Hello there !")
        
    def square(self):
        print(f"The squere is {self.n*self.n}")
    def cube(self):
        print(f"The cube is {self.n**3}")
    def squere_root(self):
        print(f"The squere root is {self.n**1/2}")
a = calculator(4)
a.GREET()
a.square()
a.cube()
a.squere_root()