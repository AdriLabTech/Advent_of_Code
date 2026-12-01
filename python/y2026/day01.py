""" Advent of Code - 2026 - Day 01 """

def part1(lines: list[str]):
    # Iteramos por cada linea para obtener su numero y guardarlo en un diccionario de <Contador, Valor>
    contador = {}
    valores_unicos = []
    
    for valor in lines:
        numero = int(valor.strip())
        if numero in contador:
            contador[numero] += 1
        else:
            valores_unicos.append(numero)
            contador[numero] = 1
    
    # Ordenamos por cantidad de apariciones y obtenemos los 3 primeros
    top_3 = sorted(contador.items(), key=lambda item: item[1], reverse=True)[:3]
    multiplicacion = 1
    for valores in top_3:
        multiplicacion *= valores[0]
    return multiplicacion

def part2(lines: list[str]):
    contador = {}
    valores_unicos = []
    
    for valor in lines:
        numero = int(valor.strip())
        if numero in contador:
            contador[numero] += 1
        else:
            valores_unicos.append(numero)
            contador[numero] = 1
    
    # Ordenamos por cantidad de apariciones y obtenemos los 3 primeros
    top_3 = sorted(contador.items(), key=lambda item: item[1])[:3]
    multiplicacion = 1
    for valores in top_3:
        multiplicacion *= valores[0]
    return multiplicacion