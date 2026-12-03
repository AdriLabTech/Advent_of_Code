""" Advent of Code - 2026 - Day 02 """

colores = "roygbv"
pos_actual = 0

def part1(lines: list[str]):
    # Representamos el mapa de colores con una cadena completa de las iniciales
    pos_actual = colores.index("r") # Segun el enunciado, siempre empezamos en rojo (0)
    distancia_total = 0
    
    for linea in lines: # una unica linea de input
        for letra in linea:
            pos_final = colores.index(letra)
            distancia_total += ((pos_final - pos_actual - 1) % 6) + 1 # Para obtener valores entre 1 y 6
            pos_actual = distancia_total
    
    return distancia_total


def calcular_maxima_distancia(pos_actual, lista_instrucciones):
    maxima_distancia = 0
    mejor_instruccion = None
    
    for instruccion in lista_instrucciones:
        pos_final_tmp = colores.index(instruccion)
        distancia = ((pos_final_tmp - pos_actual - 1) % 6) + 1
        
        if distancia >= maxima_distancia:
            maxima_distancia = distancia
            mejor_instruccion = instruccion
    
    lista_instrucciones.remove(mejor_instruccion)
    return maxima_distancia
    

def part2(lines: list[str]):
    pos_actual = colores.index("r")
    distancia_total = 0
    
    # Guardamos todas las instrucciones en una lista
    instrucciones_restantes = []
    for linea in lines:
        for letra in linea:
            instrucciones_restantes.append(letra)
    
    while len(instrucciones_restantes) != 0:
        distancia_total += calcular_maxima_distancia(pos_actual, instrucciones_restantes)
        pos_actual = distancia_total
    return distancia_total