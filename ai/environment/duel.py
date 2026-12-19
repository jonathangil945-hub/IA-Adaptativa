import gymnasium as gym
import numpy as np
from game.combat.cover import DEPLOY
from game.engine.arena import Arena, OBS_SIZE
from ai.agents.baseline import baseline


class DuelEnv(gym.Env):
    def __init__(self, opponent=None):
        # Configura los espacios de acciones y observaciones del entorno de entrenamiento.
        self.arena = Arena()
        self.opponent = opponent
        self.rotation = []
        self.episode_index = 0
        self.action_space = gym.spaces.Discrete(2*DEPLOY)
        self.observation_space = gym.spaces.Box(0,1,(OBS_SIZE,),dtype=np.float32)

    def reset(self, *, seed=None, options=None):
        # Reinicia la arena con la semilla solicitada y entrega la primera observación del agente.
        super().reset(seed=seed)
        if self.rotation:
            self.opponent = self.rotation[self.episode_index%len(self.rotation)]
            self.episode_index += 1
        self.arena.reset(int(self.np_random.integers(2**32)))
        return self.arena.observe(1), {}

    def step(self, action):
        # Simula ambas acciones y premia el daño neto con una pequeña penalización por tiempo.
        a = self.arena
        rival = self.opponent(a.observe(0)) if self.opponent else baseline(a,0)
        before = a.hp.copy()
        energy = a.players[1].energy
        threats = sum(owner==0 and np.linalg.norm(p-a.pos[1])<40 for p,_,owner,*_ in a.bullets)
        sight = a.visible()
        items = [p for p,_ in a.items]
        done, timeout = a.step([int(rival),int(action)])
        damage = before-a.hp
        reward = (damage[0]-damage[1])/100 - .0001
        reward += .001*max(0,energy-a.players[1].energy)
        if threats and sight and not a.visible():
            reward += .01
        if any(np.linalg.norm(p-a.pos[1])<=18 and
               np.linalg.norm(p-a.pos[0])>18 for p in items):
            reward += .03
        if done or timeout:
            reward += np.sign(a.hp[1]-a.hp[0])
        return a.observe(1),float(reward),done,timeout and not done,{}
