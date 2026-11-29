from tkinter import ttk,messagebox,simpledialog
import tkinter as tk
import json
import os
import random


COLS       = 27   # columnas de la cuadrícula
FILAS      = 18   # filas de la cuadrícula
TAM_BLOQUE = 40   # píxeles por celda :v
Carpeta_mapas = 'mapas'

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
    planta_etapa2: 'plata_2',
    planta_etapa3: 'planta_3',
    animal: 'animal'

}
COLORES = {
    aire:   '#1a1a2e',
    tierra:   '#8B6914',
    piedra:   '#555577',
    pasto: '#00cc66',
    animal: '#cc2200',
    fuego: '#ff6600',
    arena:     '#FFD700',
    agua:       "#0683CC",
    planta_etapa1: "#D5F855",
    planta_etapa2: "#42EE17",
    planta_etapa3: "#03970B",
    semilla: "#9BFD1B"
}

mapa_activo = [[aire] * COLS for _ in range(FILAS)]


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
    ancho_canvas = COLS  * TAM_BLOQUE   # 1080
    alto_canvas  = FILAS * TAM_BLOQUE   # 720
    
    canvas = tk.Canvas(ventana3, bg='beige',width=ancho_canvas, height=alto_canvas)
    canvas.place(x=0, y=60)
    
        # Dibujar cuadrícula
    celdas = {}
    for f in range(FILAS):
        for c in range(COLS):
            x1 = c * TAM_BLOQUE;  y1 = f * TAM_BLOQUE
            x2 = x1 + TAM_BLOQUE; y2 = y1 + TAM_BLOQUE
            rect = canvas.create_rectangle(x1, y1, x2, y2,fill='#1a1a2e', outline='#333355')
            celdas[(f, c)] = rect
    
    def actualizar_celda(f, c):
        canvas.itemconfig(celdas[(f, c)], fill=COLORES[matriz[f][c]])
    
    
    pintando = [False]
    borrando = [False]
    
    def celda_desde_evento(event):
        c = event.x // TAM_BLOQUE
        f = event.y // TAM_BLOQUE
        if 0 <= f < FILAS and 0 <= c < COLS:
            return f, c
        return None, None
    
    def click_inicio(event):
        f, c = celda_desde_evento(event)
        if f is None:
            return
        if matriz[f][c] == bloque_actual[0]:
            # Ya tiene ese bloque → quitelo
            borrando[0] = True
            pintando[0] = False
            matriz[f][c] = aire
        else:
            borrando[0] = False
            pintando[0] = True
            matriz[f][c] = bloque_actual[0]
        actualizar_celda(f, c)

    def click_arrastre(event):
        f, c = celda_desde_evento(event)
        if f is None:
            return
        if pintando[0]:
            matriz[f][c] = bloque_actual[0]
            actualizar_celda(f, c)
        elif borrando[0]:
            matriz[f][c] = aire
            actualizar_celda(f, c)
    
    def click_fin(event):
        pintando[0] = False
        borrando[0] = False
    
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
    
    for tipo in [aire,tierra,piedra,agua,planta_etapa1,planta_etapa2,planta_etapa3,fuego,animal,arena]:
        color_btn = COLORES[tipo] if tipo != aire else '#444466'
        btn = tk.Button(
            barra, text=NOMBRES[tipo],
            bg=color_btn, fg='white',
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
    def limpiar_mapa():
        if messagebox.askyesno("Limpiar", "¿Borrar todo el mapa?", parent=ventana3):
            for f in range(FILAS):
                for c in range(COLS):
                    matriz[f][c] = aire
                    actualizar_celda(f, c)
    
    tk.Button(barra2, text="Limpiar", bg='#8B2200', fg='white',font=("Courier", 10),command=limpiar_mapa).pack(side='left', padx=4)


    def guardar_mapa(): #guardar el mapa
        tiene_spawn_j = any(matriz[f][c] == piedra for f in range(FILAS) for c in range(COLS))  #tiene almenos una piedra
        tiene_spawn_e = any(matriz[f][c] == tierra for f in range(FILAS) for c in range(COLS))  #lo mismo per ocon tierra
        tiene_meta    = any(matriz[f][c] == animal      for f in range(FILAS) for c in range(COLS)) #lo mismo pero con animal
        advertencias  = []
        if not tiene_spawn_j:
            advertencias.append("• No hay spawn del jugador (bloque verde)")
        if not tiene_spawn_e:
            advertencias.append("• No hay spawn del enemigo (bloque rojo)")
        if not tiene_meta:
            advertencias.append("• No hay meta (bloque dorado)")
        if advertencias:
            if not messagebox.askyesno("Advertencia",
                                    "El mapa tiene problemas:\n" + "\n".join(advertencias) +
                                    "\n\n¿Guardarlo igual?", parent=ventana3):
                return
    
        nombre = simpledialog.askstring("Guardar mapa", "Nombre del mapa:", parent=ventana3)
        if not nombre:
            return
        nombre = nombre.strip().replace(' ', '_')
        if not nombre:
            return
    
        os.makedirs(Carpeta_mapas, exist_ok=True)   
        ruta  = os.path.join(Carpeta_mapas, f"{nombre}.json")   #ruta pa guardar el mapa
        datos = {"nombre": nombre, "filas": FILAS, "cols": COLS, "matriz": matriz}  #datos del mapa
        with open(ruta, 'w') as f:
            json.dump(datos, f, indent=2)
        messagebox.showinfo("Guardado", f"Mapa guardado como '{nombre}.json'", parent=ventana3)
    
    tk.Button(barra2, text="💾 Guardar", bg='#8B6914', fg='white',font=("Courier", 10),
            command=lambda:guardar_mapa).pack(side='left', padx=4)

    
    #tk.Button(barra2, text="📂 Cargar", bg='#334477', fg='white',font=("Courier", 10),command=lambda: ventana_mapas_guardados(cargar_en_editor,ventana3)).pack(side='left', padx=4)# ── Ver mapas guardados 
    #tk.Button(barra2, text="📋 Mis mapas", bg='#224422', fg='white',font=("Courier", 10),command=lambda:ventana_mapas_guardados(padre=ventana3)).pack(side='left', padx=4)
    
        
    tk.Label(barra2, text="Click = poner/borrar  |  Arrastrar = pintar",bg='#16213e', fg='#aaaacc', font=("Courier", 9)).pack(side='right', padx=10)
    
    tk.Button(ventana3, text="Salir", bg='gray', fg='white',command=ventana3.destroy).place(x=1050, y=15)
    
    ventana3.mainloop()

mapa()