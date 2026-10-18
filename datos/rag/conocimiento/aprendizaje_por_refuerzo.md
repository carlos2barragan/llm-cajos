# Aprendizaje por refuerzo

El aprendizaje por refuerzo es el tipo de aprendizaje automático en el que un agente aprende a tomar decisiones interactuando con un entorno. En cada paso observa el estado, elige una acción y recibe una recompensa (positiva o negativa). Su objetivo es aprender una estrategia, llamada política, que maximice la recompensa acumulada a largo plazo.

## Conceptos clave

Estado: la situación en la que está el agente. Acción: lo que puede hacer. Recompensa: la señal numérica que indica lo bueno o malo del resultado. Política: la regla que dice qué acción tomar en cada estado. Función de valor: cuánta recompensa futura se espera desde un estado. Factor de descuento: cuánto valen las recompensas futuras frente a las inmediatas.

## Exploración y explotación

El agente debe equilibrar dos cosas: explotar lo que ya sabe que funciona y explorar acciones nuevas que podrían ser mejores. Si solo explota, puede quedarse con una estrategia mediocre; si solo explora, nunca aprovecha lo aprendido.

## Algoritmos

Q-learning aprende el valor de cada acción en cada estado. En 2013-2015 DeepMind combinó Q-learning con redes neuronales (DQN) y logró jugar a videojuegos de Atari a partir de los píxeles. Los métodos de gradiente de política, como PPO, ajustan directamente la política. Los métodos actor-crítico combinan ambas ideas.

## Logros

AlphaGo y AlphaZero dominaron el go, el ajedrez y el shogi; AlphaStar y OpenAI Five alcanzaron nivel profesional en StarCraft II y Dota 2. También se usa en robótica, control de sistemas y optimización de centros de datos.

## Refuerzo con retroalimentación humana (RLHF)

Los asistentes conversacionales como ChatGPT se afinan con aprendizaje por refuerzo a partir de preferencias humanas: personas comparan respuestas del modelo, se entrena un modelo de recompensa que imita esas preferencias y luego se optimiza el modelo de lenguaje para obtener buena puntuación. Variantes posteriores usan principios escritos o retroalimentación de otra IA, y el refuerzo con recompensas verificables (por ejemplo, si un problema de matemáticas o un programa es correcto) se usa para entrenar modelos que razonan paso a paso.

## Dificultades

Necesita muchísimas interacciones, puede aprovechar fallos en la definición de la recompensa en vez de resolver la tarea real (el llamado reward hacking) y es difícil de aplicar en el mundo físico, donde equivocarse es caro.
