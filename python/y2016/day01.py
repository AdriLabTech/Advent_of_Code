"""Advent of Code 2016 - Dia 1"""

def part1(lines: list[str]):
    movimientos = lines[0].split(", ")
    pos_x = 0
    pos_y = 0
    direccion = 0
    
    dx = [0, 1, 0, -1]
    dy = [1, 0, -1, 0]
    # Norte = 0 | Este = 1 | Sur = 2 | Oeste = 3
    
    for m in movimientos:
        direccion_cadena = m[0]
        cantidad = int(m[1:])
        if direccion_cadena == "L":
            direccion = (direccion + 3) % 4
        elif direccion_cadena == "R":
            direccion = (direccion + 1) % 4
        
        pos_x += dx[direccion] * cantidad
        pos_y += dy[direccion] * cantidad

    return abs(pos_x) + abs(pos_y)

def part2(lines: list[str]):
    movimientos = lines[0].split(", ")
    pos_x = 0
    pos_y = 0
    direccion = 0
    
    dx = [0, 1, 0, -1]
    dy = [1, 0, -1, 0]
    # Norte = 0 | Este = 1 | Sur = 2 | Oeste = 3
    
    mis_movimientos = [(0, 0)]
    
    for m in movimientos:
        direccion_cadena = m[0]
        cantidad = int(m[1:])
        if direccion_cadena == "L":
            direccion = (direccion + 3) % 4
        elif direccion_cadena == "R":
            direccion = (direccion + 1) % 4
        
        for _ in range(cantidad):
            pos_x += dx[direccion]
            pos_y += dy[direccion]
            posicion = (pos_x, pos_y)
            if posicion in mis_movimientos:
                return abs(pos_x) + abs(pos_y)
            mis_movimientos.append(posicion)
            
    return None
