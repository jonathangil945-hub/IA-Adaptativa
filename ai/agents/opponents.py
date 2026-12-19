from collections import defaultdict
import numpy as np
from ai.memory.history import recent


def situation(obs):
    # Agrupa observaciones similares según la posición relativa y las señales públicas del duelo.
    dx,dy = obs[2]-obs[0],obs[3]-obs[1]
    return (int(np.sign(dx)),int(np.sign(dy)),abs(dx)<.25,bool(obs[7]),bool(obs[9]))


def human_policy(framesets=None):
    # Agrupa acciones humanas por situación para simular un rival con el estilo registrado.
    """Empirical opponent sampled from comparable public situations."""
    samples = defaultdict(list)
    for frames in recent() if framesets is None else framesets:
        for frame in frames:
            samples[situation(frame['player_obs'])].append(frame['actions'][0])
    if not samples:
        return None
    rng = np.random.default_rng(42)

    def predict(obs):
        # Sortea una acción observada o avanza disparando si falta un ejemplo para esa situación.
        choices = samples.get(situation(obs))
        if choices:
            return choices[rng.integers(len(choices))]
        from game.engine.arena import MOVES, WIDTH, HEIGHT
        return 9 + np.argmax(MOVES@((obs[2:4]-obs[:2])*[WIDTH,HEIGHT]))
    return predict


def frozen(model):
    # Usa predicciones deterministas del modelo para mantener estable al rival de práctica.
    return lambda obs: int(model.predict(obs,deterministic=True)[0])
