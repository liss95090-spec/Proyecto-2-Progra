from tkinter import ttk,messagebox,simpledialog,filedialog
from PIL import Image,ImageTk
import tkinter as tk
import json
import os
import random


N_MIN = 20         # tamaño mínimo de la matriz (N x N)
N_MAX = 100        # tamaño máximo de la matriz (N x N)
N          = 30   # tamaño: la matriz es cuadrada, N x N
COLS       = N    # columnas de la cuadrícula (se cambia al configurar N)
FILAS      = N    # filas de la cuadrícula (se cambia al configurar N)
LADO_CANVAS = 720 # píxeles del lado del canvas (cuadrado)
TAM_BLOQUE = LADO_CANVAS // N   # píxeles por celda (se recalcula al cambiar N)
Carpeta_mapas = 'mapas'
RUTA_BASE = os.path.dirname(os.path.abspath(__file__))

aire=0
arena=1 
agua=2
piedra=3
tierra=4
fuego=5
semilla=6
pasto=7 #se genera por interaccion de agua y tierra no se puede seleccionar manualmente
planta_etapa1=8
planta_etapa2=9
planta_etapa3=10
animal=11

Plantas= (planta_etapa1,planta_etapa2,planta_etapa3)

# ── constantes de la simulación de elementos ──
Inflamables = (pasto, semilla, planta_etapa1, planta_etapa2, planta_etapa3)  # lo que el fuego puede quemar
VECINOS = ((-1, 0), (1, 0), (0, -1), (0, 1))   # arriba, abajo, izquierda, derecha
VELOCIDAD = 100         # milisegundos entre cada paso de la simulación
DURACION_FUEGO = 25     # pasos que dura una celda de fuego
PROB_PROPAGAR = 0.25    # probabilidad de que el fuego pase a un vecino inflamable en cada paso
PROB_PASTO = 0.15       # probabilidad de que la tierra mojada se vuelva pasto en cada paso

# ── constantes de plantas y animales ──
PASOS_CRECER = 20       # la planta sube una etapa cada 10 pasos (con 1 crece en cada paso)
ANIMAL_RETARDO = 2      # el animal camina una vez cada 3 pasos (si no, iría muy rápido)
ANIMAL_COME = True      # el animal come plantas
ANIMAL_MUERE_FUEGO = True   # el animal desaparece al tocar el fuego
Suelo = (piedra, tierra, pasto, arena)   # sobre lo que el animal puede subir un escalón





NOMBRES = {     # define nombres para facilitar su uso
    aire:   'aire',
    tierra:   'tierra',
    agua:   'agua',
    piedra: 'piedra',
    arena: 'arena',
    fuego: 'fuego',
    semilla: 'semilla',
    pasto: 'pasto',
    planta_etapa1: 'planta_1',
    planta_etapa2: 'planta_2',
    planta_etapa3: 'planta_3',
    animal: 'animal'
}
COLORES = {
    aire:   '#B2FFFF',
    tierra:   '#8B6914',
    piedra:   '#555577',
    pasto: '#00cc66',
    animal: "#a300cc",
    fuego: '#ff6600',
    arena:     '#FFD700',
    agua:       "#0683CC",
    planta_etapa1: "#D5F855",
    planta_etapa2: "#42EE17",
    planta_etapa3: "#03970B",
    semilla: "#9BFD1B"
}

Sprites = {
    animal: 'Sprite-animal.png',
    planta_etapa1: 'Sprite-planta_00.png',
    planta_etapa2: 'Sprite-planta_01.png',
    planta_etapa3: 'Sprite-planta_10.png',
    fuego: 'Sprite-fuego.png'

}

mapa_activo = [[aire] * COLS for _ in range(FILAS)]

def spawn_desde_mapa(matriz, tipo):
    
    for f in range(FILAS):    #Devuelve (cx, cy) del centro del spawn, o None si no hay
        for c in range(COLS):
            if matriz[f][c] == tipo:
                cx = c * TAM_BLOQUE + TAM_BLOQUE // 2
                cy = f * TAM_BLOQUE + TAM_BLOQUE // 2
                return cx, cy
    return None

def mapa():
    ventana3 = tk.Tk()
    ventana3.title("Creador de mapas")
    ventana3.geometry("1100x800")
    ventana3.configure(bg='#1a1a2e')
    ventana3.resizable(width=False, height=False)
    ventana3.grab_set()

    
    matriz = [[aire] * COLS for _ in range(FILAS)] #matriz para el mapa
    
    bloque_actual = [aire]

        # ── Canvas
    # (el canvas es un cuadrado de LADO_CANVAS píxeles; el tamaño de cada celda sale de N)
    canvas = tk.Canvas(ventana3, bg='beige', width=LADO_CANVAS, height=LADO_CANVAS)
    canvas.place(x=0, y=60)

    celdas = {}

    imagenes_originales = {}    # tipo, imagen PIL cargada una vez
    imagenes_tk = {}            # (tipo, tamaño de celda) -> PhotoImage (se guarda para que Python no la borre)
    sprites_en_canvas = {}      # (fila, columna) -> id del sprite dibujado en el canvas

    for tipo_sprite, archivo in Sprites.items():
        ruta = os.path.join(RUTA_BASE, archivo)
        try:
            imagenes_originales[tipo_sprite] = Image.open(ruta).convert('RGBA')
        except Exception as e:
            print("Ruta intentada:", ruta)
            print("¿Existe el archivo?:", os.path.exists(ruta))
            print("Error real:", repr(e))

    def imagen_sprite(tipo,altura = 1):
                    # devuelve el sprite de ese tipo ajustado al tamaño actual de celda, o None si no tiene nadota
        if tipo not in imagenes_originales:
            return None
        clave = (tipo, TAM_BLOQUE,altura)
        if clave not in imagenes_tk:
            ajustada = imagenes_originales[tipo].resize((TAM_BLOQUE, TAM_BLOQUE*altura), Image.Resampling.LANCZOS)
            imagenes_tk[clave] = ImageTk.PhotoImage(ajustada)
        return imagenes_tk[clave]

    def color_celda(tipo):
                # si el elemento tiene sprite, el fondo es el del aire
        if tipo in imagenes_originales:
            return COLORES[aire]
        return COLORES[tipo]


    def dibujar_sprite(f, c):
        # quita el sprite anterior de la celda y, si el elemento actual tiene sprite, lo dibuja
        viejo = sprites_en_canvas.pop((f, c), None)
        if viejo is not None:
            canvas.delete(viejo)
        tipo = matriz[f][c]
        cx = c * TAM_BLOQUE + TAM_BLOQUE // 2

        if tipo in Plantas:
            # una planta es una columna de celdas iguales apiladas: se dibuja UNA sola imagen alta,
            # apoyada en la celda de más abajo (base) y que ocupa todo el tramo hasta la cima
            base = f
            while base + 1 < FILAS and matriz[base + 1][c] == tipo:
                base += 1
            cima = f
            while cima - 1 >= 0 and matriz[cima - 1][c] == tipo:
                cima -= 1
            for ff in range(cima, base + 1):            # borra las imágenes sueltas de ese tramo
                suelta = sprites_en_canvas.pop((ff, c), None)
                if suelta is not None:
                    canvas.delete(suelta)
            img = imagen_sprite(tipo, base - cima + 1)
            if img is not None:
                sprites_en_canvas[(base, c)] = canvas.create_image(cx, (base + 1) * TAM_BLOQUE, image=img, anchor='s')
            return

        img = imagen_sprite(tipo)
        if img is not None:
            cy = f * TAM_BLOQUE + TAM_BLOQUE // 2
            sprites_en_canvas[(f, c)] = canvas.create_image(cx, cy, image=img)

    def dibujar_cuadricula():
        # dibuja toda la cuadrícula según el N actual (también se usa al cambiar N)
        canvas.delete('all')    #borra todo
        celdas.clear()
        sprites_en_canvas.clear()
        borde = '#333355'
        if TAM_BLOQUE < 10:
            borde = ''              # con celdas muy chicas se quita el borde para que se vean los colores
        for f in range(FILAS):
            for c in range(COLS):
                x1 = c * TAM_BLOQUE
                y1 = f * TAM_BLOQUE
                x2 = x1 + TAM_BLOQUE
                y2 = y1 + TAM_BLOQUE
                rect = canvas.create_rectangle(x1, y1, x2, y2, fill=color_celda(matriz[f][c]), outline=borde)
                celdas[(f, c)] = rect
                
        for f in range(FILAS):
            for c in range(COLS):
                dibujar_sprite(f, c)

    dibujar_cuadricula()
    

    
    def actualizar_celda(f, c):
        canvas.itemconfig(celdas[(f, c)], fill=color_celda(matriz[f][c]))
        dibujar_sprite(f, c)

        for ff in (f - 1, f + 1):
            if 0 <= ff < FILAS and matriz[ff][c] in Plantas:
                dibujar_sprite(ff, c)


    herramienta = ['pincel']        # herramienta activa: 'pincel', 'borrador' o 'area'
    botones_herramienta = {}
    pincel_var = tk.IntVar(value=1) # tamaño del pincel: lado del cuadrado, en celdas
    inicio_area = [None, None]      # celda donde empezó a marcar el área (fila, columna)
    vista_area = [None]             # rectángulo blanco de vista previa del área

    def seleccionar_herramienta(nombre):
        herramienta[0] = nombre
        for h, b in botones_herramienta.items():
            b.config(relief='sunken' if h == nombre else 'raised',
                    bd=4         if h == nombre else 2)

    def celda_desde_evento(event):
        c = event.x // TAM_BLOQUE
        f = event.y // TAM_BLOQUE
        if 0 <= f < FILAS and 0 <= c < COLS:
            return f, c
        return None, None

    def celda_limite(event):
        # igual que la anterior, pero si el mouse sale del mapa usa la celda más cercana del borde
        c = min(max(event.x // TAM_BLOQUE, 0), COLS - 1)
        f = min(max(event.y // TAM_BLOQUE, 0), FILAS - 1)
        return f, c

    def pintar_con_pincel(f, c):
        # pinta un cuadrado de pincel x pincel celdas centrado en (f, c); nunca se sale de la matriz
        tipo = bloque_actual[0]
        if herramienta[0] == 'borrador':
            tipo = aire
        t = pincel_var.get()
        f0 = f - t // 2
        c0 = c - t // 2
        for ff in range(f0, f0 + t):
            for cc in range(c0, c0 + t):
                if 0 <= ff < FILAS and 0 <= cc < COLS:
                    matriz[ff][cc] = tipo
                    actualizar_celda(ff, cc)

    def rellenar_area(f1, c1, f2, c2, tipo):
        # convierte todas las casillas del rectángulo en el elemento elegido
        for ff in range(min(f1, f2), max(f1, f2) + 1):
            for cc in range(min(c1, c2), max(c1, c2) + 1):
                matriz[ff][cc] = tipo
                actualizar_celda(ff, cc)

    def mover_vista_area(f, c):
        # dibuja el rectángulo de vista previa entre la celda inicial y la celda (f, c)
        x1 = min(inicio_area[1], c) * TAM_BLOQUE
        y1 = min(inicio_area[0], f) * TAM_BLOQUE
        x2 = (max(inicio_area[1], c) + 1) * TAM_BLOQUE
        y2 = (max(inicio_area[0], f) + 1) * TAM_BLOQUE
        canvas.coords(vista_area[0], x1, y1, x2, y2)

    def click_inicio(event):
        if herramienta[0] == 'area':
            f, c = celda_limite(event)
            inicio_area[0] = f
            inicio_area[1] = c
            vista_area[0] = canvas.create_rectangle(0, 0, 0, 0, outline='white', width=2, dash=(4, 2))
            mover_vista_area(f, c)
        else:
            f, c = celda_desde_evento(event)
            if f is None:
                return
            pintar_con_pincel(f, c)

    def click_arrastre(event):
        if herramienta[0] == 'area':
            if inicio_area[0] is not None:
                f, c = celda_limite(event)
                mover_vista_area(f, c)
        else:
            f, c = celda_desde_evento(event)
            if f is None:
                return
            pintar_con_pincel(f, c)

    def click_fin(event):
        if herramienta[0] == 'area' and inicio_area[0] is not None:
            f, c = celda_limite(event)
            rellenar_area(inicio_area[0], inicio_area[1], f, c, bloque_actual[0])
            canvas.delete(vista_area[0])
            inicio_area[0] = None
            inicio_area[1] = None

    canvas.bind("<ButtonPress-1>",   click_inicio)
    canvas.bind("<B1-Motion>",       click_arrastre)
    canvas.bind("<ButtonRelease-1>", click_fin)
    
    
        
    barra = tk.Frame(ventana3, bg='#16213e', height=60) #barra para seleccionar
    barra.place(x=0, y=0, width=1100)
    
    tk.Label(barra, text="Bloque:", bg='#16213e', fg='white',font=("Courier", 11)).pack(side='left', padx=(10, 4))
    
    botones_bloque = {}

    def seleccionar_bloque(tipo):
        bloque_actual[0] = tipo
        for t, b in botones_bloque.items():
            b.config(relief='sunken' if t == tipo else 'raised',
                    bd=4         if t == tipo else 2)
        if herramienta[0] == 'borrador':   # al elegir un bloque se vuelve al pincel
            seleccionar_herramienta('pincel')
    
    for tipo in [aire,tierra,piedra,agua,semilla,planta_etapa1,planta_etapa2,planta_etapa3,fuego,animal,arena]:
        color_btn = COLORES[tipo] if tipo != aire else '#B2FFFF'
        btn = tk.Button(
            barra, text=NOMBRES[tipo],
            bg=color_btn, fg='black',
            font=("Courier", 10), relief='raised', bd=2,
            command=lambda t=tipo: seleccionar_bloque(t)
        )
        btn.pack(side='left', padx=4, pady=8)
        botones_bloque[tipo] = btn
    
    seleccionar_bloque(tierra)   # bloque por defecto

        # Separador visual
    tk.Label(barra, text="|", bg='#16213e', fg='#555577').pack(side='left', padx=6)
    barra2 = tk.Frame(ventana3, bg='#0f0f1a', height=35)
    barra2.place(x=0, y=45, width=1100)

        # ── Limpiar ───────────────────────────────────────────────────────────────
    def reiniciar_estados():
        # deja en cero los datos auxiliares (fuego, dirección del animal...) con el tamaño N actual
        vida_fuego[:] = [[0] * COLS for _ in range(FILAS)]
        origen_fuego[:] = [[aire] * COLS for _ in range(FILAS)]
        movido[:] = [[False] * COLS for _ in range(FILAS)]
        dir_animal[:] = [[0] * COLS for _ in range(FILAS)]
        contador_pasos[0] = 0
        inicio_area[0] = None               # si estaba marcando un área, se cancela
        inicio_area[1] = None

    def limpiar_mapa():
        if messagebox.askyesno("Limpiar", "¿Borrar todo el mapa?", parent=ventana3):
            for f in range(FILAS):
                for c in range(COLS):
                    matriz[f][c] = aire
                    actualizar_celda(f, c)
            reiniciar_estados()             # también se reinician los estados internos

    tk.Button(barra2, text="Limpiar", bg='#8B2200', fg='white',font=("Courier", 10),command=limpiar_mapa).pack(side='left', padx=4)


    # ── guardar y cargar mapas ──

    def guardar_mapa(): #guardar el mapa
        nombre = simpledialog.askstring("Guardar mapa", "Nombre del mapa:", parent=ventana3)
        if not nombre:
            return
        nombre = nombre.strip().replace(' ', '_')
        limpio = ''
        for letra in nombre:                # solo letras, números, - y _ (otros caracteres dan error en el archivo)
            if letra.isalnum() or letra in '-_':
                limpio = limpio + letra
        nombre = limpio
        if not nombre:
            messagebox.showerror("Nombre inválido", "El nombre debe tener letras o números.", parent=ventana3)
            return

        os.makedirs(Carpeta_mapas, exist_ok=True)
        ruta  = os.path.join(Carpeta_mapas, f"{nombre}.json")   #ruta pa guardar el mapa
        if os.path.exists(ruta):
            if not messagebox.askyesno("Sobrescribir", f"Ya existe '{nombre}.json'.\n¿Reemplazarlo?", parent=ventana3):
                return

        filas_texto = []
        for fila in matriz:
            filas_texto.append('    ' + json.dumps(fila))
        texto = ('{\n'
                 '  "nombre": ' + json.dumps(nombre) + ',\n'
                 '  "n": ' + json.dumps(FILAS) + ',\n'
                 '  "filas": ' + json.dumps(FILAS) + ',\n'
                 '  "cols": ' + json.dumps(COLS) + ',\n'
                 '  "codigos": ' + json.dumps(NOMBRES) + ',\n'
                 '  "matriz": [\n' + ',\n'.join(filas_texto) + '\n  ]\n'
                 '}\n')
        try:
            with open(ruta, 'w', encoding='utf-8') as archivo:
                archivo.write(texto)
        except OSError:
            messagebox.showerror("Error al guardar", "No se pudo escribir el archivo.", parent=ventana3)
            return
        messagebox.showinfo("Guardado", f"Mapa guardado como '{nombre}.json'", parent=ventana3)

    tk.Button(barra2, text="💾 Guardar", bg='#8B6914', fg='white',font=("Courier", 10),
            command=guardar_mapa).pack(side='left', padx=4)

    def validar_mapa(datos):
        # revisa el contenido del archivo; devuelve '' si es un mapa válido o el motivo del error
        if type(datos) != dict or 'matriz' not in datos:
            return "El archivo no tiene el formato de un mapa (falta 'matriz')."
        m = datos['matriz']
        if type(m) != list or len(m) == 0:
            return "La matriz está vacía o no es una lista."
        n = len(m)
        if n < N_MIN or n > N_MAX:
            return "El tamaño del mapa debe estar entre 20 y 100."
        for fila in m:
            if type(fila) != list or len(fila) != n:
                return "La matriz debe ser cuadrada (N x N)."
            for codigo in fila:
                if type(codigo) != int or codigo not in NOMBRES:
                    return "La matriz tiene un código de elemento que no existe."
        if 'n' in datos and datos['n'] != n:
            return "El tamaño N del archivo no coincide con su matriz."
        return ''

    def cargar_mapa():
        global COLS, FILAS, TAM_BLOQUE      
        carpeta = os.getcwd()
        if os.path.isdir(Carpeta_mapas):
            carpeta = Carpeta_mapas
        ruta = filedialog.askopenfilename(parent=ventana3, title="Cargar mapa", initialdir=carpeta,
                                          filetypes=[("Mapas (*.json)", "*.json")])
        if not ruta:
            return
        try:
            with open(ruta, 'r', encoding='utf-8') as archivo:
                datos = json.load(archivo)
        except (OSError, ValueError):       # no se pudo abrir o no es un JSON válido
            messagebox.showerror("Error al cargar", "No se pudo leer el archivo (no existe o no es un JSON válido).", parent=ventana3)
            return
        motivo = validar_mapa(datos)
        if motivo != '':
            messagebox.showerror("Mapa inválido", motivo, parent=ventana3)
            return

        # el mapa ya es válido
        n = len(datos['matriz'])
        COLS = n
        FILAS = n
        TAM_BLOQUE = LADO_CANVAS // n
        matriz[:] = [list(fila) for fila in datos['matriz']]
        reiniciar_estados()
        var_n.set(n)                        # la barra de N muestra el tamaño del mapa cargado
        dibujar_cuadricula()

    tk.Button(barra2, text="📂 Cargar", bg='#334477', fg='white',font=("Courier", 10),
            command=cargar_mapa).pack(side='left', padx=4)


    
    
    # ── cambiar N con la barra  ──
    espera_n = [None]       # temporizador: evita redibujar en cada valor que pasa la barra mientras se arrastra

    def redimensionar(lista, n, vacio):
        # devuelve una matriz n x n con lo que cabía de la anterior, pegada abajo a la izquierda
        nueva = [[vacio] * n for _ in range(n)]
        for f in range(min(n, FILAS)):
            for c in range(min(n, COLS)):
                nueva[n - 1 - f][c] = lista[FILAS - 1 - f][c]
        return nueva

    def aplicar_n():
        global COLS, FILAS, TAM_BLOQUE      # el resto del código lee estos valores, así que se cambian aquí
        espera_n[0] = None
        n = var_n.get()
        if n == FILAS:
            return
        # las listas se reemplazan "por dentro" ([:]) para que todas las funciones sigan usando las mismas
        matriz[:] = redimensionar(matriz, n, aire)
        vida_fuego[:] = redimensionar(vida_fuego, n, 0)
        origen_fuego[:] = redimensionar(origen_fuego, n, aire)
        dir_animal[:] = redimensionar(dir_animal, n, 0)
        movido[:] = [[False] * n for _ in range(n)]
        COLS = n
        FILAS = n
        TAM_BLOQUE = LADO_CANVAS // n
        inicio_area[0] = None               # si estaba marcando un área, se cancela
        inicio_area[1] = None
        dibujar_cuadricula()

    def al_mover_n(valor):
        # espera 200 ms sin movimientos de la barra antes de cambiar el tamaño
        if espera_n[0] is not None:
            ventana3.after_cancel(espera_n[0])
        espera_n[0] = ventana3.after(200, aplicar_n)

    panel = tk.Frame(ventana3, bg='#16213e')
    panel.place(x=735, y=70, width=355, height=290)

    tk.Label(panel, text="Herramienta:", bg='#16213e', fg='white', font=("Courier", 11)).place(x=10, y=8)
    x_boton = 10
    for h, texto in [('pincel', 'Pincel'), ('borrador', 'Borrador'), ('area', 'Área')]:
        b = tk.Button(panel, text=texto, bg='#334477', fg='white', font=("Courier", 10), relief='raised', bd=2,
                      command=lambda t=h: seleccionar_herramienta(t))
        b.place(x=x_boton, y=35, width=105)
        botones_herramienta[h] = b
        x_boton = x_boton + 115
    seleccionar_herramienta('pincel')       # herramienta por defecto

    tk.Label(panel, text="Tamaño del pincel (celdas):", bg='#16213e', fg='white', font=("Courier", 10)).place(x=10, y=85)
    tk.Scale(panel, from_=1, to=15, orient='horizontal', variable=pincel_var, length=330,
             bg='#16213e', fg='white', troughcolor='#0f0f1a', highlightthickness=0).place(x=10, y=105)

    tk.Label(panel, text="Tamaño del mapa N x N (20 a 100):", bg='#16213e', fg='white', font=("Courier", 10)).place(x=10, y=170)
    var_n = tk.IntVar(value=N)              # IntVar muestra el número en la barra sin convertirlo a texto
    tk.Scale(panel, from_=N_MIN, to=N_MAX, orient='horizontal', variable=var_n, command=al_mover_n, length=330,
             bg='#16213e', fg='white', troughcolor='#0f0f1a', highlightthickness=0).place(x=10, y=190)

    tk.Label(panel, text="Área: arrastra para marcar un rectángulo\ny se rellena con el bloque elegido.",
             bg='#16213e', fg='#aaaacc', font=("Courier", 9), justify='left').place(x=10, y=245)
        
    tk.Label(barra2, text="Click o arrastrar = pintar  |  Área = rectángulo",bg='#16213e', fg='#aaaacc', font=("Courier", 9)).pack(side='right', padx=10)
    
    tk.Button(ventana3, text="Salir", bg='gray', fg='white',command=ventana3.destroy).place(x=1050, y=15)


    vida_fuego = [[0] * COLS for _ in range(FILAS)]  #pasos que le quedan al fuego
    origen_fuego = [[aire] * COLS for _ in range(FILAS)] #que habia antes de que se prendiera

    movido =[[False] * COLS for _ in range(FILAS)] #evita que una celda se mueva 2 veces por paso

    simulando =[False]
    id_after =[None]

    dir_animal = [[0] * COLS for _ in range(FILAS)]  #hacia dónde camina cada animal (1 derecha, -1 izquierda, 0 sin asignar)
    contador_pasos = [0]  #cuenta los pasos de la simulación



    def dentro(f,c):
        # True si la posición está dentro de la matriz
        return 0 <= f< FILAS and 0 <= c < COLS

    def es_aire(f,c):
        # True si la posición existe y está vacía
        return dentro(f,c) and matriz[f][c]==aire

    def poner(f,c,tipo):

        matriz
        matriz[f][c] = tipo
        movido[f][c] = True
        actualizar_celda(f, c)

    def mover(f1, c1, f2, c2):
        # lleva el elemento de (f1,c1) a (f2,c2) dejando aire atrás
        tipo = matriz[f1][c1]
        matriz[f1][c1] = aire
        actualizar_celda(f1, c1)
        poner(f2, c2, tipo)

    def hay_vecino(f, c, tipo):
        # True si alguno de los 4 vecinos es del tipo indicado
        for df, dc in VECINOS:
            if dentro(f + df, c + dc) and matriz[f + df][c + dc] == tipo:
                return True
        return False

    # ── Arena y semilla: caen y, si hay obstáculo, se deslizan en diagonal ─
    def espacio_para_caer(f, c, tipo):
        # el aire siempre sirve; el agua solo si el que cae es arena
        if not dentro(f, c):
            return False
        if matriz[f][c] == aire:
            return True
        return tipo == arena and matriz[f][c] == agua

    def intercambiar(f1, c1, f2, c2):
        # cambia de lugar dos celdas (la arena baja y el agua sube)
        a = matriz[f1][c1]
        b = matriz[f2][c2]
        poner(f1, c1, b)
        poner(f2, c2, a)

    def caer(f1, c1, f2, c2):
        if matriz[f2][c2] == agua:
            intercambiar(f1, c1, f2, c2)
        else:
            mover(f1, c1, f2, c2)

    def mover_arena(f, c):
        tipo = matriz[f][c]
        if espacio_para_caer(f + 1, c, tipo):
            caer(f, c, f + 1, c)
            return
        lado = random.choice([-1, 1])
        if espacio_para_caer(f + 1, c + lado, tipo):
            caer(f, c, f + 1, c + lado)
        elif espacio_para_caer(f + 1, c - lado, tipo):
            caer(f, c, f + 1, c - lado)

    # ── Agua: cae, y si no puede caer fluye hacia los lados ──
    def mover_agua(f, c):
        if es_aire(f + 1, c):
            mover(f, c, f + 1, c)
            return
        lado = random.choice([-1, 1])
        if es_aire(f, c + lado):
            mover(f, c, f, c + lado)
        elif es_aire(f, c - lado):
            mover(f, c, f, c - lado)

   # ── Semilla: cae como la arena, pero si queda sobre pasto germina ──
    def procesar_semilla(f, c):
        if dentro(f + 1, c) and matriz[f + 1][c] == pasto:
            poner(f, c, planta_etapa1)
        else:
            mover_arena(f, c)

    # ── Tierra: fija, pero si recibe agua (arriba o a los lados) se vuelve pasto ──
    def procesar_tierra(f, c):
        mojada = False
        if dentro(f - 1, c) and matriz[f - 1][c] == agua:
            mojada = True
        if dentro(f, c - 1) and matriz[f][c - 1] == agua:
            mojada = True
        if dentro(f, c + 1) and matriz[f][c + 1] == agua:
            mojada = True
        if mojada and random.random() < PROB_PASTO:
            poner(f, c, pasto)

    # ── Fuego: se apaga con agua, se propaga, dura poco y al acabar deja tierra o aire ──
    def procesar_fuego(f, c):
        # fuego recién dibujado por el usuario: aún no tiene vida asignada
        if vida_fuego[f][c] == 0:
            vida_fuego[f][c] = DURACION_FUEGO
            origen_fuego[f][c] = aire

        #el agua lo apaga y la celda vuelve a lo que era antes
        if hay_vecino(f, c, agua):
            vida_fuego[f][c] = 0
            poner(f, c, origen_fuego[f][c])
            return

        #se propaga poco a poco a los vecinos inflamables
        for df, dc in VECINOS:
            ff = f + df
            cc = c + dc
            if dentro(ff, cc) and not movido[ff][cc] and matriz[ff][cc] in Inflamables:
                if random.random() < PROB_PROPAGAR:
                    origen_fuego[ff][cc] = matriz[ff][cc]
                    vida_fuego[ff][cc] = DURACION_FUEGO
                    poner(ff, cc, fuego)

        #se va consumiendo; al acabarse, el pasto quemado queda como tierra
        vida_fuego[f][c] -= 1
        if vida_fuego[f][c] <= 0:
            if origen_fuego[f][c] == pasto:
                poner(f, c, tierra)
            else:
                poner(f, c, aire)

    # ── Planta: crece por etapas como una columna hacia arriba (1, 2 y 3 celdas) ──
    def procesar_planta(f, c):
        if not (dentro(f + 1, c) and matriz[f + 1][c] in (pasto, tierra)):
            return
        tipo = matriz[f][c]
        if tipo == planta_etapa3:
            return                          # ya tiene el tamaño máximo
        if contador_pasos[0] % PASOS_CRECER != 0:
            return                          # crece una etapa cada PASOS_CRECER pasos                        
        altura = tipo - planta_etapa1 + 1   # celdas que ocupa ahora (1 o 2)
        # necesita espacio libre (aire o su propia planta) encima para crecer
        for i in range(1, altura + 1):
            if not (es_aire(f - i, c) or (dentro(f - i, c) and matriz[f - i][c] == tipo)):
                return                      # sin espacio: deja de crecer
        for i in range(altura + 1):         # toda la columna sube a la siguiente etapa
            poner(f - i, c, tipo + 1)

   # ── Animal ──
    def mover_animal(f1, c1, f2, c2, d):
        # mueve el animal y también su dirección
        mover(f1, c1, f2, c2)
        dir_animal[f1][c1] = 0
        dir_animal[f2][c2] = d

    def comer_planta(f, c):
        # elimina todas las celdas de la planta que está en la columna c
        fila = f
        while dentro(fila, c) and matriz[fila][c] in Plantas:
            poner(fila, c, aire)
            fila -= 1
        fila = f + 1
        while dentro(fila, c) and matriz[fila][c] in Plantas:
            poner(fila, c, aire)
            fila += 1

    def cae_en_agua(f, c):
        # True si al bajar por la columna c desde la fila f lo primero que se encuentra es agua
        fila = f + 1
        while es_aire(fila, c):
            fila += 1
        return dentro(fila, c) and matriz[fila][c] == agua

    def procesar_animal(f, c):
        # si toca el fuego, desaparece
        if ANIMAL_MUERE_FUEGO and hay_vecino(f, c, fuego):
            poner(f, c, aire)
            return

        if dir_animal[f][c] == 0:     # animal recién dibujado: empieza yendo a la derecha
            dir_animal[f][c] = 1
        d = dir_animal[f][c]

        # gravedad: si no tiene suelo debajo, cae (nunca cae dentro del agua)
        if es_aire(f + 1, c):
            mover_animal(f, c, f + 1, c, d)
            return

        # camina solo una vez cada ANIMAL_RETARDO pasos
        if contador_pasos[0] % ANIMAL_RETARDO != 0:
            return

        nc = c + d
        if not dentro(f, nc):
            dir_animal[f][c] = -d    # llegó al borde de la matriz: se devuelve
            return
        destino = matriz[f][nc]
        if destino == aire:
            if cae_en_agua(f, nc):
                dir_animal[f][c] = -d    # evita entrar al agua: se devuelve
            else:
                mover_animal(f, c, f, nc, d)
        elif ANIMAL_COME and destino in Plantas:
            comer_planta(f, nc)
            mover_animal(f, c, f, nc, d)
        elif destino in Suelo and es_aire(f - 1, nc) and es_aire(f - 1, c):
            mover_animal(f, c, f - 1, nc, d)    # sube un escalón de una celda
        else:
            dir_animal[f][c] = -d           # obstáculo (agua, piedra alta...): se devuelve


    # ── Un paso completo de la simulación ──
    def paso_simulacion():
        contador_pasos[0] += 1
        for f in range(FILAS):
            for c in range(COLS):
                movido[f][c] = False

        # de abajo hacia arriba para que lo que cae no se procese dos veces
        for f in range(FILAS - 1, -1, -1):
            for c in range(COLS):
                tipo = matriz[f][c]
                if tipo != fuego:           # si ya no es fuego (borrado, limpiado...) se reinicia su estado
                    vida_fuego[f][c] = 0
                    origen_fuego[f][c] = aire
                if tipo !=animal:
                    dir_animal[f][c]=0
                
                if movido[f][c]:
                    continue
                if tipo == arena:
                    mover_arena(f, c)
                elif tipo == agua:
                    mover_agua(f, c)
                elif tipo == semilla:
                    procesar_semilla(f, c)
                elif tipo == tierra:
                    procesar_tierra(f, c)
                elif tipo == fuego:
                    procesar_fuego(f, c)
                elif tipo in Plantas:
                    procesar_planta(f, c)
                elif tipo == animal:
                    procesar_animal(f, c)



    def simular():
        paso_simulacion()
        if simulando[0]:
            id_after[0] = ventana3.after(VELOCIDAD, simular)

    def alternar_simulacion():
        if simulando[0]:
            simulando[0] = False
            if id_after[0] is not None:
                ventana3.after_cancel(id_after[0])
            boton_sim.config(text="▶ Iniciar")
        else:
            simulando[0] = True
            boton_sim.config(text="⏸ Pausar")
            simular()


    boton_sim = tk.Button(barra2, text="▶ Iniciar", bg='#226622', fg='white',font=("Courier", 10),command=alternar_simulacion)
    boton_sim.pack(side='left', padx=4)





    ventana3.mainloop()

mapa()