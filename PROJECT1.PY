#  Project 1 : Snake , Water & Gun game
"""
1 for Snake
-1 for Water
0 for Gun

"""
import random
computer = random.choice([-1 , 0 , 1])
youstr = (input("Enter your choice: "))
yourdict = {"s" : 1 ,"w" : -1,"g" : 0 }
reversedict = {1 : "Snake" , -1 : "Water" , 0 : "Gun"}
you = yourdict[youstr]

print(f" You choose {reversedict[you]} \n Computer chose {reversedict[computer]}")
if (computer == you ):
    print("Match Draw")
else:
    if (computer==-1 and you == 1):
        print("YOU WIN!")
    elif(computer == -1 and you == 0):
        print("YOU LOSE!")
    elif (computer== 1 and you == 0):
        print("YOU WIN!")
    elif(computer == 1 and you == -1):
        print("YOU LOSE!")
    elif (computer== 0 and you == -1):
        print("YOU WIN!")
    elif(computer == 0 and you == 1):
        print("YOU LOSE!")
    else:
         print("something went wrong :(")