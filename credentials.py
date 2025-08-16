from enum import Enum

username = 'YOUR_USERNAME'
password = 'YOUR_PASSWORD'

class month(Enum):
    JAN = 1
    FEB = 2
    MAR = 3
    APR = 4
    MAY = 5
    JUN = 6
    JUL = 7
    AUG = 8
    SPT = 9
    OCT = 10
    NOV = 11
    DEC = 12

def get_month(m):
    match m:
        case 1:
            return month.JAN
        case 2:
            return month.FEB
        case 3:
            return month.MAR
        case 4:
            return month.APR
        case 5:
            return month.MAY
        case 6:
            return month.JUN
        case 7:
            return month.JUL
        case 8:
            return month.AUG
        case 9:
            return month.SPT
        case 10:
            return month.OCT
        case 11:
            return month.NOV
        case 12:
            return month.DEC