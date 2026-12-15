"""Original 5-bit scanlines for the courtroom font. Row values use base 32."""
import string

CHARS = " " + string.ascii_uppercase + string.ascii_lowercase + "0123456789.,!?'-:;()/+" + '"'
# Eight rows per capital, six per lowercase body. g,j,p,q,y extend below.
SHAPES = {
    " ":"0", "A":"ehhhvhhh", "B":"uhhuhhhu", "C":"ehgggghe",
    "D":"shhhhhhs", "E":"vggugggv", "F":"vggugggg", "G":"ehggnhhe",
    "H":"hhhvhhhh", "I":"e444444e", "J":"711111he", "K":"hikokihh",
    "L":"gggggggv", "M":"hrtllhhh", "N":"hplljjhh", "O":"ehhhhhhe",
    "P":"uhhhuggg", "Q":"ehhhhlid", "R":"uhhhukih", "S":"ehge11he",
    "T":"v4444444", "U":"hhhhhhhe", "V":"hhhhhaa4", "W":"hhhlllla",
    "X":"hha44ahh", "Y":"hha44444", "Z":"v12488gv",
    "a":"00e1fhjf", "b":"ggmphhhu", "c":"00fggggf", "d":"11djhhhf",
    "e":"00ehvgge", "f":"689s8888", "g":"00fhhhf1e", "h":"ggmphhhh",
    "i":"40444446", "j":"20222222c", "k":"gghikokj", "l":"c4444446",
    "m":"00qlllll", "n":"00mphhhh", "o":"00ehhhhe", "p":"00uhhhugg",
    "q":"00fhhhf11", "r":"00mphggg", "s":"00fge11u", "t":"88u88896",
    "u":"00hhhhjf", "v":"00hhhaa4", "w":"00hhllla", "x":"00ha44ah",
    "y":"00hhhhf1e", "z":"00v248gv",
    "0":"ehjllphe", "1":"4c44444e", "2":"eh1248gv", "3":"u11e11hu",
    "4":"26aiiv22", "5":"vggu11he", "6":"egguhhhe", "7":"v1122444",
    "8":"ehhehhhe", "9":"ehhf111e", ".":"000000cc", ",":"000000cc8",
    "!":"44444404", "?":"eh124404", "'":"448", "-":"0000e",
    ":":"00cc00cc", ";":"00cc00cc8", "(":"24888842", ")":"84222248",
    "/":"1122448g", '"':"aaa", "+":"00044v44",
}

def tile(ch):
    rows = [int(c,32) for c in SHAPES[ch] if c!=" "]
    rows += [0]*(9-len(rows))
    # Stretch stems, retain fine horizontal detail and a soft right edge.
    pixels = bytearray()
    for y in (None,None,0,1,1,2,3,4,5,5,6,7,8,8,None,None):
        bits = rows[y] if y is not None else 0
        ink = [0]+[15 if bits & (16>>x) else 0 for x in range(5)]+[0,0]
        for x in range(6,0,-1):
            if not ink[x] and ink[x-1]:
                ink[x] = 7
        pixels.extend(ink[x]+16*ink[x+1] for x in range(0,8,2))
    return bytes(pixels)
