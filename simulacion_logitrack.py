import salabim as sim
import matplotlib.pyplot as plt

sim.yieldless(False)

# ==========================================================
# GENERADOR PSEUDOALEATORIO LCG
# ==========================================================

class LCG:

    def __init__(self, semilla=42, a=1103515245, c=12345, m=2**31):

        self.x = semilla
        self.a = a
        self.c = c
        self.m = m

    def next(self):

        self.x = (self.a * self.x + self.c) % self.m

        return self.x / self.m

    def uniform(self, minimo, maximo):

        return minimo + (maximo - minimo) * self.next()

    def probabilidad(self, p):

        return self.next() < p


# ==========================================================
# CONFIGURACIÓN GENERAL
# ==========================================================

DURACION_SIMULACION = 480

rng = LCG()

estadisticas = {

    "pedidos_generados": 0,
    "pedidos_aprobados": 0,
    "pedidos_rechazados": 0,
    "pedidos_despachados": 0,
    "pedidos_devueltos_calidad": 0,

    "cola_validacion": 0,
    "cola_alistamiento": 0,
    "cola_calidad": 0,
    "cola_correccion": 0,
    "cola_entrega": 0,

    "ocupados_asesores": 0,
    "ocupados_auxiliares": 0,
    "ocupados_supervisor": 0,
    "ocupados_conductores": 0
}


# ==========================================================
# DATOS PARA GRÁFICAS
# ==========================================================

historial_tiempo = []

historial_validacion = []

historial_alistamiento = []

historial_calidad = []

historial_correccion = []

historial_entrega = []


# ==========================================================
# REGISTRO DE MÉTRICAS
# ==========================================================

class MonitorSistema(sim.Component):

    def process(self):

        while True:

            historial_tiempo.append(env.now())

            historial_validacion.append(
                estadisticas["cola_validacion"]
            )

            historial_alistamiento.append(
                estadisticas["cola_alistamiento"]
            )

            historial_calidad.append(
                estadisticas["cola_calidad"]
            )

            historial_correccion.append(
                estadisticas["cola_correccion"]
            )

            historial_entrega.append(
                estadisticas["cola_entrega"]
            )

            yield self.hold(5)


# ==========================================================
# PEDIDO
# ==========================================================

class Pedido(sim.Component):

    def setup(self, numero):

        self.numero = numero

    def process(self):

        estadisticas["pedidos_generados"] += 1

        # ==================================================
        # VALIDACIÓN
        # ==================================================

        estadisticas["cola_validacion"] += 1

        yield self.request(asesores)

        estadisticas["cola_validacion"] -= 1

        estadisticas["ocupados_asesores"] += 1

        yield self.hold(rng.uniform(8, 15))

        estadisticas["ocupados_asesores"] -= 1

        self.release(asesores)

        # ==================================================
        # RECHAZO
        # ==================================================

        if rng.probabilidad(0.10):

            estadisticas["pedidos_rechazados"] += 1

            return

        estadisticas["pedidos_aprobados"] += 1

        # ==================================================
        # ALISTAMIENTO
        # ==================================================

        estadisticas["cola_alistamiento"] += 1

        yield self.request(auxiliares)

        estadisticas["cola_alistamiento"] -= 1

        estadisticas["ocupados_auxiliares"] += 1

        if rng.probabilidad(0.60):

            yield self.hold(rng.uniform(15, 25))

        else:

            yield self.hold(rng.uniform(30, 45))

        estadisticas["ocupados_auxiliares"] -= 1

        self.release(auxiliares)

        # ==================================================
        # CALIDAD
        # ==================================================

        estadisticas["cola_calidad"] += 1

        yield self.request(supervisor)

        estadisticas["cola_calidad"] -= 1

        estadisticas["ocupados_supervisor"] += 1

        yield self.hold(rng.uniform(5, 12))

        # ==================================================
        # DEVOLUCIÓN POR CALIDAD
        # ==================================================

        if rng.probabilidad(0.15):

            estadisticas["pedidos_devueltos_calidad"] += 1

            estadisticas["ocupados_supervisor"] -= 1

            self.release(supervisor)

            # ==============================================
            # CORRECCIÓN
            # ==============================================

            estadisticas["cola_correccion"] += 1

            yield self.request(auxiliares)

            estadisticas["cola_correccion"] -= 1

            estadisticas["ocupados_auxiliares"] += 1

            yield self.hold(rng.uniform(10, 20))

            estadisticas["ocupados_auxiliares"] -= 1

            self.release(auxiliares)

            # ==============================================
            # REVISIÓN FINAL
            # ==============================================

            yield self.request(supervisor)

            estadisticas["ocupados_supervisor"] += 1

            yield self.hold(rng.uniform(5, 12))

        estadisticas["ocupados_supervisor"] -= 1

        self.release(supervisor)

        # ==================================================
        # ENTREGA
        # ==================================================

        estadisticas["cola_entrega"] += 1

        yield self.request(conductores)

        estadisticas["cola_entrega"] -= 1

        estadisticas["ocupados_conductores"] += 1

        yield self.hold(rng.uniform(60, 120))

        estadisticas["ocupados_conductores"] -= 1

        self.release(conductores)

        estadisticas["pedidos_despachados"] += 1


# ==========================================================
# GENERADOR DE PEDIDOS
# ==========================================================

class GeneradorPedidos(sim.Component):

    def process(self):

        numero = 1

        while env.now() < DURACION_SIMULACION:

            Pedido(numero=numero)

            numero += 1

            yield self.hold(rng.uniform(1, 3))


# ==========================================================
# ENTORNO
# ==========================================================

env = sim.Environment(trace=False)

env.animate(True)

env.background_color("black")

env.width(1450)

env.height(820)

env.speed(10)


# ==========================================================
# RECURSOS
# ==========================================================

asesores = sim.Resource("Asesores", capacity=1)

auxiliares = sim.Resource("Auxiliares", capacity=1)

supervisor = sim.Resource("Supervisor", capacity=1)

conductores = sim.Resource("Conductores", capacity=1)


# ==========================================================
# INTERFAZ VISUAL
# ==========================================================

sim.AnimateText(
    text="SIMULACIÓN LOGITRACK S.A.S.",
    x=420,
    y=760,
    fontsize=28,
    textcolor="white"
)


# ==========================================================
# FUNCIÓN PARA ETAPAS
# ==========================================================

def crear_etapa(
    nombre,
    x,
    y,
    color,
    cola_key,
    recurso_texto
):

    sim.AnimateRectangle(
        (0, 0, 210, 90),
        x=x,
        y=y,
        fillcolor=color,
        linecolor="white",
        linewidth=3
    )

    sim.AnimateText(
        text=nombre,
        x=x + 35,
        y=y + 55,
        fontsize=16,
        textcolor="white"
    )

    sim.AnimateText(
        text=lambda k=cola_key:
        f"En cola: {estadisticas[k]}",
        x=x + 35,
        y=y - 35,
        fontsize=14,
        textcolor="white"
    )

    sim.AnimateText(
        text=recurso_texto,
        x=x + 20,
        y=y - 65,
        fontsize=13,
        textcolor="white"
    )


# ==========================================================
# ETAPAS
# ==========================================================

crear_etapa(
    "VALIDACIÓN",
    60,
    570,
    "blue",
    "cola_validacion",
    lambda:
    f"Asesores ocupados: {estadisticas['ocupados_asesores']}/1"
)

crear_etapa(
    "ALISTAMIENTO",
    330,
    570,
    "green",
    "cola_alistamiento",
    lambda:
    f"Auxiliares ocupados: {estadisticas['ocupados_auxiliares']}/1"
)

crear_etapa(
    "CALIDAD",
    600,
    570,
    "orange",
    "cola_calidad",
    lambda:
    f"Supervisor ocupado: {estadisticas['ocupados_supervisor']}/1"
)

crear_etapa(
    "CORRECCIÓN",
    870,
    570,
    "purple",
    "cola_correccion",
    lambda:
    f"Auxiliar ocupado: {estadisticas['ocupados_auxiliares']}/1"
)

crear_etapa(
    "ENTREGA",
    1140,
    570,
    "red",
    "cola_entrega",
    lambda:
    f"Conductores ocupados: {estadisticas['ocupados_conductores']}/1"
)


# ==========================================================
# PANEL DE CONTADORES
# ==========================================================

sim.AnimateRectangle(
    (0, 0, 360, 230),
    x=60,
    y=80,
    fillcolor="20%gray",
    linecolor="white",
    linewidth=2
)

sim.AnimateText(
    text="CONTADORES",
    x=90,
    y=275,
    fontsize=20,
    textcolor="white"
)

sim.AnimateText(
    text=lambda:
    f"Pedidos generados: {estadisticas['pedidos_generados']}",
    x=90,
    y=235,
    fontsize=16,
    textcolor="white"
)

sim.AnimateText(
    text=lambda:
    f"Pedidos aprobados: {estadisticas['pedidos_aprobados']}",
    x=90,
    y=200,
    fontsize=16,
    textcolor="white"
)

sim.AnimateText(
    text=lambda:
    f"Pedidos rechazados: {estadisticas['pedidos_rechazados']}",
    x=90,
    y=165,
    fontsize=16,
    textcolor="white"
)

sim.AnimateText(
    text=lambda:
    f"Devueltos calidad: {estadisticas['pedidos_devueltos_calidad']}",
    x=90,
    y=130,
    fontsize=16,
    textcolor="white"
)

sim.AnimateText(
    text=lambda:
    f"Pedidos despachados: {estadisticas['pedidos_despachados']}",
    x=90,
    y=95,
    fontsize=16,
    textcolor="white"
)


# ==========================================================
# EJECUCIÓN
# ==========================================================

MonitorSistema()

GeneradorPedidos()

env.run(DURACION_SIMULACION)


# ==========================================================
# RESULTADOS EN CONSOLA
# ==========================================================

print("\n============== RESULTADOS ==============")

print("Pedidos generados:",
      estadisticas["pedidos_generados"])

print("Pedidos aprobados:",
      estadisticas["pedidos_aprobados"])

print("Pedidos rechazados:",
      estadisticas["pedidos_rechazados"])

print("Pedidos devueltos por calidad:",
      estadisticas["pedidos_devueltos_calidad"])

print("Pedidos despachados:",
      estadisticas["pedidos_despachados"])


# ==========================================================
# GRÁFICA 1 - CRECIMIENTO DE COLAS
# ==========================================================

plt.figure(figsize=(12, 6))

plt.plot(
    historial_tiempo,
    historial_validacion,
    label="Validación"
)

plt.plot(
    historial_tiempo,
    historial_alistamiento,
    label="Alistamiento"
)

plt.plot(
    historial_tiempo,
    historial_calidad,
    label="Calidad"
)

plt.plot(
    historial_tiempo,
    historial_correccion,
    label="Corrección"
)

plt.plot(
    historial_tiempo,
    historial_entrega,
    label="Entrega"
)

plt.title("Comportamiento de Colas en el Tiempo")

plt.xlabel("Tiempo de simulación")

plt.ylabel("Pedidos en cola")

plt.legend()

plt.grid(True)

plt.show()


# ==========================================================
# GRÁFICA 2 - RESULTADOS GENERALES
# ==========================================================

categorias = [
    "Generados",
    "Aprobados",
    "Rechazados",
    "Devueltos",
    "Despachados"
]

valores = [
    estadisticas["pedidos_generados"],
    estadisticas["pedidos_aprobados"],
    estadisticas["pedidos_rechazados"],
    estadisticas["pedidos_devueltos_calidad"],
    estadisticas["pedidos_despachados"]
]

plt.figure(figsize=(10, 6))

plt.bar(categorias, valores)

plt.title("Resultados Generales del Sistema")

plt.ylabel("Cantidad de pedidos")

plt.grid(axis="y")

plt.show()