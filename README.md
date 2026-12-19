# Soul AI

Duelo local, mazmorra en equipo y práctica contra Mahoraga, Satoru Gojo o Ryomen Sukuna. Ejecuta desde la raíz en PowerShell con Python 3.11.
Si ya tienes el entorno instalado, basta con el último comando.

```powershell
py -3.11 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\venv\Scripts\python.exe main.py
```

## Jugar

Selecciona con clic, flechas y Enter o stick y A. M o la opción Volver al inicio
en la pausa abandona la partida. Back también vuelve al inicio si no lo has
asignado a otra acción. R o Start reinicia el modo actual.

### Diez Sombras

Elige la franja inferior del menú para jugar los tres combates en equipo.
R o Start reinicia toda la secuencia. Entre combates, ambos héroes recuperan
como mínimo 50 HP, incluso si uno cayó. Conservan sus armas y cargas de Púrpura.

1. **Sukuna en el cuerpo de Megumi** tiene 9.000 HP. Esquiva las franjas de
   corte, el agua perforante y la carga del buey. Los perros atacan por turnos.
   Cuando aparezca Nue, sal de los círculos violetas. Si aparece el ciervo,
   inflige 250 de daño durante la carga para impedir que cure 320 HP.
   El santuario golpea cuatro veces. A partir de 4.500 HP, Desmantelar corta
   en cruz y los ataques se preparan un 15 % más rápido. La ventana para
   interrumpir al ciervo se mantiene.
2. **Mahoraga** surge tras la invocación. Cambia de arma cuando se adapte.
3. **Sukuna de la era Heian** aparece tras el regreso del portador y conserva
   sus tres fases, sus objetos adicionales y el dash de 1,5 segundos.

La invocación combina los sprites de Arisrad y Mahoraga con una animación
pixel art sincronizada con los 17,53 segundos de audio del video de Arnold
Zoldyck. Esc pausa imagen y sonido. El juego solo usa el audio extraído.
Para regenerarlo desde el MP4, instala `imageio-ffmpeg` y ejecuta
`python prepare_invocation.py`.

### Ulti Púrpura

En mazmorra y en las tres prácticas de jefe, recoge seis orbes violetas
para llenar tu barra de la izquierda. La barra derecha pertenece a tu aliada.
Cada orbe carga solo a quien lo recoge. La carga se conserva entre oleadas
y se reinicia al empezar otra partida. Durante el combate aparecen hasta
dos orbes cada cinco segundos, con un máximo de cuatro en el suelo.

Pulsa **G** o **LB** con la barra llena para disparar al jefe o al objetivo
automático. Puedes reasignar el botón en pausa. El proyectil atraviesa muros
y causa 1.200 de daño una vez por enemigo. No consume carga si no hay blanco,
si estás caído o inmovilizado, durante el salto de Mahoraga o con el Infinito
activo. Un jefe que se vuelva invulnerable durante el trayecto puede evitarlo.
La aliada lanza su propia ulti contra jefes o grupos de tres o más enemigos.

### Anillos de fuego y veneno

Gojo y Sukuna añaden ataques circulares a sus técnicas. Los puntos naranjas
avisan con 0,37 segundos de antelación. El primer anillo sale a los 4 segundos.
En la fase inicial lanzan 24 proyectiles cada 4 segundos. Desde la segunda
fase lanzan 32 cada 3 segundos. Cada anillo inflige como máximo 20 de daño
por héroe. Usa las paredes para cortar la trayectoria.

A los 5 segundos aparece una marca verde bajo cada héroe vivo. Las marcas
se repiten cada 6 segundos en la primera fase y cada 5 en las siguientes.
Tienes medio segundo para salir de su radio de 56 píxeles. El veneno dura
4 segundos e inflige 4 de daño cada medio segundo sin acumularse.

### Ryomen Sukuna · Era Heian

Ambos héroes recargan el dash en 1,5 segundos. Aparecen tres objetos normales cada 10 segundos en lugar de dos. En cada aparición hay un 1/7 de probabilidad de recibir además un botiquín o un escudo, con la misma probabilidad para ambos.

Selecciona la quinta tarjeta o llega a la oleada 30. Los jefes vuelven a
aparecer cada 30 oleadas en el mismo orden. Durante los 2,5 segundos de
encarnación, Sukuna es invulnerable. Aprovecha para recoger orbes.

| Fase | Vida | Qué cambia |
|---|---|---|
| I | Hasta el 68 % | Alterna asaltos, golpes, cortes, rayos y rupturas del suelo. |
| II | Desde el 68 % | Aparecen el Santuario Malevolente, el Horno divino y abanicos de siete cortes. |
| III | Desde el 32 % | El santuario cambia de forma, Sukuna anticipa más el movimiento y dispara once cortes por abanico. |

Las marcas se fijan al comenzar cada ataque. Cambia de dirección después
del aviso. Las paredes bloquean Desmantelar y el abanico de cortes, pero
el Corte del mundo las atraviesa. Tienes 1,4 segundos para salir del
santuario de 247,8 píxeles de radio y evitar seis pulsos de 12 de daño.
El Horno que le sigue explota en un radio de 136 píxeles.
Cada abanico puede golpear una vez a cada héroe. La aliada conserva su
propia experiencia de combate contra Sukuna.

Sprites de Arisrad en la hoja JPG de la era Heian de `posibles diseños`.
Referencia de técnicas en [ORICON](https://www.oricon-group.com/news/2921/).

### Satoru Gojo

La cuarta tarjeta inicia la práctica en pareja. En mazmorra, Mahoraga aparece
en la oleada 10, Gojo en la 20 y Sukuna en la 30. El ciclo se repite.
La aliada guarda preferencias distintas para cada jefe.

Gojo tiene 10.000 HP. Evita la atracción de Azul, la explosión de Rojo y
los golpes después del teletransporte. Cuando combine ambas esferas para
formar Púrpura, sal de las líneas violetas. El proyectil atraviesa muros.
Púrpura inflige 52 de daño directo y 26 al otro héroe si está a 72 píxeles
o menos del impacto. Cada lanzamiento solo puede dañar una vez a cada héroe.

En el impacto aéreo, Gojo se teletransporta encima de un héroe y golpea
el suelo. Sal del círculo naranja en 0,52 segundos para evitar 32 de daño
y el empujón. Puede encadenar dos impactos en la primera fase y tres en
la segunda. Si ambos héroes siguen en pie, alterna los objetivos.

La ráfaga de patadas encadena tres impactos de 13 de daño en un radio de
78 píxeles. Rojo aéreo golpea en un radio de 111 píxeles, inflige 33 de daño
y empuja. El Vacío Infinito tiene un radio de 208,6 píxeles. Si sigues dentro
al terminar los 71 pasos de aviso, recibes 14 de daño y quedas inmovilizado
durante 55 pasos. El juego simula 60 pasos por segundo.

El Infinito empieza con 500 HP. Rómpelo con ataques normales para abrir
una ventana de 9 segundos. El golpe que rompe la barrera no transfiere
daño sobrante a Gojo. La barra azul muestra la resistencia restante y
la dorada indica cuánto tiempo queda antes de que vuelva el Infinito.
Tu aliada reserva Púrpura para esa ventana.

Al bajar a 5.000 HP, Seis Ojos anticipa el desplazamiento antes del aviso.
Una vez marcado, el ataque mantiene su dirección. Sal del círculo del
Vacío Infinito para evitar la inmovilización. Gojo puede usar la técnica
inversa al llegar al 75 % de vida y de nuevo al 35 %. Cada curación exige
un segundo de preparación, restaura 300 HP y tiene 20 segundos de recarga.

Sprites de JustOruma en `posibles diseños/dmkq1yv-05108ed2-6847-4abc-a7aa-86e3f3b0ec72.png`.
Referencia de las técnicas en [ORICON](https://www.oricon-group.com/news/2821/).

### Mahoraga

Al adaptarse a un arma, Mahoraga hace sonar la rueda. La adaptación
no crea círculos de daño bajo los héroes.

La tercera tarjeta inicia un combate directo junto a la IA contra el jefe
de la oleada 10. R o Start repite el combate con la rueda y la vida reiniciadas.
La aliada aprende de estos intentos y reutiliza esa experiencia al encontrar
al jefe en la mazmorra. Las estadísticas de oleadas permanecen separadas.
La rueda usa [Mahoraga Devine Wheel adapting sound](https://www.myinstants.com/en/instant/mahoraga-devine-wheel-adapting-sound-37087/)
en `assets/sounds/wheel.mp3`. Es un clip de la comunidad sin procedencia oficial
verificada. Para sustituirlo en ambos modos, coloca un WAV en `assets/sounds/wheel.wav`.
Si faltan ambos archivos, se usa el sonido sintetizado.

### Mazmorra en equipo

El personaje azul y la IA verde sobreviven juntos hasta caer los dos. Las
oleadas son infinitas, con cinco segundos de descanso. En la oleada N aparecen
10 + 5 × N monstruos con 25 + 10 × N HP. Los impactos normales causan 7 + N de daño.
Hay hasta 24 enemigos simultáneos y el resto entra por tandas. La velocidad
máxima de los monstruos es de 2,2 píxeles por paso.

Los violetas atacan de cerca. Aproximadamente uno de cada cuatro es naranja
y lanza un orbe cada tres segundos si ve a un héroe a 240 píxeles o menos.
El orbe recorre dos píxeles por paso. Las columnas, paredes y escudos protegen
al equipo. El jugador apunta al enemigo visible más cercano. La aliada puede
priorizar a quien amenaza al integrante más débil. No hay fuego amigo.

Si alguien cae, permanece junto a su cruz dos segundos sin una barrera de por
medio. Puedes seguir disparando. Alejarte interrumpe el rescate. El compañero
regresa con 45 HP y dos segundos de protección. Si caen ambos termina la partida.

Hay dos mejoras iniciales y otra cada cinco segundos. Cada baja tiene un 65 %
de probabilidad de dejar una mejora al instante. Solo los héroes en pie pueden
recogerlas. El mapa conserva hasta doce mejoras y sustituye primero la más antigua.

Antes del rescate la aliada estima el tiempo de llegada, los enemigos cercanos,
los orbes en vuelo y su margen de vida y escudo. Si el riesgo es alto, intenta
despejar la zona antes de volver. La estimación puede fallar.

En data/matches/team.sqlite3 se registran las oleadas, estrategias y derrotas
finales. El algoritmo UCB compara resultados por tramos de dificultad y prueba
variantes de las mejores combinaciones de distancia al compañero, retirada y
reserva para rescates. Puntúa supervivencia, progreso, vida de ambos, rescates,
caídas y tiempo. La táctica Mixta identifica las variantes generadas.

### Enemigos especiales y jefe

Los monstruos verdes dejan veneno al morir. Durante cuatro segundos, la zona
causa 4 HP de daño cada medio segundo. Varias zonas superpuestas comparten
el mismo intervalo. Los rojos se activan al acercarse o al morir. El círculo
rojo avisa durante 0,7 segundos antes de una explosión de 24 de daño.

Al limpiar las oleadas 10, 40, 70 y así sucesivamente aparece Mahoraga, con 10.000 HP y sin
escudo. Se mueve a 0,55 píxeles por paso. Sus orbes viajan a 1,9 píxeles
por paso y causan 32 de daño. En la primera fase lanza 24 orbes en círculo
cada 1,1 segundos, incluso mientras prepara el corte. Durante los saltos
interrumpe las ráfagas. Al llegar a 5.000 HP lanza 32 cada 0,85 segundos y marca
el suelo bajo los héroes cada cuatro segundos. Tienes un segundo para salir
antes de que se active el veneno.

La rueda suma el daño de ambos héroes por arma. Al acumular 350 de daño con
un arma, Mahoraga gira la rueda, recupera hasta 100 HP y queda inmune a esa arma.
Conserva tres inmunidades. La cuarta sustituye a la más antigua, que aparece
primera bajo su barra de vida. La aliada elige otra arma del arsenal
cuando Mahoraga se vuelve inmune a la actual.

El corte a distancia mide 112 píxeles, causa 28 de daño y se anuncia con
0,5 segundos de antelación. Busca cobertura o esquívalo de lado. De cerca,
un círculo dorado anuncia un golpe de 30 HP con 0,8 segundos de aviso.
Durante el salto Mahoraga es invulnerable. Sal del círculo de aterrizaje
en 0,7 segundos para evitar 35 de daño.

El renderizador usa las diez vistas y la rueda del GIF de referencia en
assets/sprites/guardian.gif. El archivo original permanece en posibles diseños.

Cada victoria contra el jefe otorga al equipo una mejora aleatoria acumulable
que dura hasta el final de la partida. Puede sumar 4 de daño por impacto,
15 % de cadencia base o regenerar 1 HP por segundo. Se conserva al caer y
revivir. La barra superior muestra los totales.

### Duelo y controles comunes

WASD mueve al personaje azul a 150 píxeles por segundo en la arena de 882 × 496.
En cooperativo, pulsa Shift o el botón A del mando para hacer un dash de hasta 90 píxeles en la última dirección de movimiento. El compañero esquiva automáticamente si tiene al menos dos enemigos cerca y detecta una salida más segura. Cada uno tiene 0,2 segundos de protección y 3 segundos de recarga. La barra celeste sobre la de vida indica la disponibilidad del dash.
Mantén el clic izquierdo o Espacio para disparar hacia el rival.
El clic derecho o E alterna la burbuja y conserva su carga. Absorbe 50 puntos, deja pasar el exceso
y tarda 8 segundos en recuperarse al agotarse. R inicia otra ronda y descarta
una ronda inconclusa. Al finalizar el tiempo gana quien tenga más vida.

Las columnas bloquean el paso y la trayectoria de los disparos. Ambos jugadores
ven la arena completa desde arriba. La línea de tiro se determina por geometría.
Los centros de las columnas se separan al menos 80 píxeles. Cada columna mide 40
y el personaje ocupa 20, dejando pasillos conectados incluso al considerar su tamaño.

Cada 15 segundos aparece un objeto que se recoge al tocarlo. Las mejoras duran
5 segundos con temporizadores independientes, incluso al repetir un tipo.

| Icono | Efecto |
| --- | --- |
| III | Dos proyectiles adicionales por disparo |
| >> | +1,25 píxeles por paso |
| X | +5 de daño por proyectil |
| !! | Aumenta la cadencia |
| + | Recupera 5 HP cada segundo |
| H | Recupera 30 HP al instante |
| E | Restaura el escudo y cancela el enfriamiento |

## Mando de Xbox 360

Pulsa Esc para pausar el combate y abrir los ajustes. Selecciona una acción
con clic o con las flechas y Enter, y pulsa el botón o gatillo deseado.
Si ya estaba asignado, las acciones intercambian sus controles. También puedes
usar las flechas laterales sin conectar el mando. La línea Entrada muestra los
botones pulsados. Esc cancela una asignación pendiente o reanuda el juego.

Elige el stick izquierdo o derecho y ajusta la zona muerta si el personaje se
mueve solo. La cruceta sigue disponible. Los ajustes se guardan automáticamente
en data/gamepad.json. Elige Restaurar controles para recuperar estos valores.

Conecta el mando antes o durante la partida. El juego usa el primer mando
compatible que detecte SDL y actualiza las indicaciones de la pantalla.
Puedes seguir usando el teclado y el ratón en cualquier momento.

| Control | Acción |
| --- | --- |
| Stick izquierdo o cruceta | Mover en ocho direcciones |
| RT | Mantener para disparar con apuntado automático |
| LT | Activar o desactivar el escudo con cada pulsación |
| RB | Colocar una pared |
| Stick libre (derecho por defecto) | Inclinar para elegir y soltar para equipar |
| X | Apertura manual opcional |
| Y | Cambiar de arma |
| Start | Reiniciar la ronda, incluso si está en curso |

## Paredes de emergencia

Pulsa C para colocar una pared de 48 × 8 píxeles entre tu personaje y el rival.
Ambos empiezan con tres cargas. Cada 15 segundos aparece una caja dorada C+
independiente de los potenciadores. Tócala para sumar una carga.

Cada pared tiene 100 HP y bloquea el paso y los disparos en ambos sentidos.
Su barra cambia a rojo al quedar 30 HP o menos. Permanece hasta que se rompe
o acaba la ronda. Si falta espacio, conservas la carga. Puedes usar C con el
escudo activo o agotado. El contador aparece en la barra superior.

## Armas de la arena

Empiezas con Pulso. Inclina el stick libre hacia un arma y suéltalo para
equiparla sin detener el combate. B cancela antes de soltar.
Con teclado abre la rueda con F, elige con ratón o flechas y confirma con clic izquierdo o Enter.
Las teclas 1 a 6 equipan directamente incluso con la rueda cerrada.
Esc, clic derecho o B cancelan. Q o Y vuelve al arma anterior.
Cambiar conserva el tiempo pendiente hasta el siguiente disparo.
La aliada elige entre las mismas seis armas según distancia e inmunidades.

| Arma | Estilo |
| --- | --- |
| Pulso | Equilibrio inicial |
| Chispa | Disparos rápidos de poco daño |
| Abanico | Cinco orbes que cubren un arco amplio |
| Cometa | Proyectil veloz y potente con pausa larga |
| Geminis | Dos orbes que se separan a distancia |
| Espada | Corte circular de 42 de daño en un radio de 64 píxeles |

Selecciona Espada en la rueda y ataca con clic izquierdo, Espacio o RT. El ataque
se repite cada 0,45 segundos mientras mantengas pulsado el control.
Las paredes bloquean el corte. Cada nivel de disparo triple amplía el
radio de la espada en 10 píxeles.
En cooperativo, el corte empuja a los monstruos hasta 18 píxeles en 0,1 segundos.
Las paredes frenan el empujón. El jefe recibe el daño sin desplazarse.

## Aprendizaje local

### Adaptación durante la partida

En cada paso, la IA evalúa los cambios de vida, las bajas, los rescates y
el resultado según su rol. En duelo, incluso con PPO, ajusta la preferencia
por cada maniobra. En mazmorra, la aliada y la horda reciben señales opuestas.
Cada 20 pasos pueden cambiar de maniobra. Los valores recientes tienen más
peso y una pequeña preferencia inicial favorece la política base.

Ante Mahoraga la aliada compara tres combinaciones de distancia y riesgo de
rescate. Reconsidera su elección cada segundo o al cambiar de fase, cruzar
el umbral de salud baja o necesitar el jugador un rescate. También cuenta el
daño neto al jefe. La esquiva y el cambio de arma conservan sus propias reglas.

La tabla `feedback` de `data/matches/encounters.sqlite3` guarda los valores,
las visitas y las señales negativas por rol, situación y acción. Una señal
negativa puede deberse a daño inevitable. Se guarda cada 300 pasos, al terminar
la oleada o partida, al reiniciar, al volver al menú y al cerrar normalmente.
Una partida interrumpida conserva lo aprendido sin contar como derrota.
Las prácticas automáticas de oleadas y duelos usan una cola independiente.

### Políticas tácticas

Hay tres políticas independientes en models/hybrid. La primera dirige el
movimiento del rival de duelo, la segunda apoya al compañero y la tercera
coordina al grupo enemigo. Cada 20 pasos eligen una maniobra según distancia,
vida visible y línea de visión. El motor mantiene las colisiones, la cadencia
y las reglas de rescate.

La imitación inicial clasifica los desplazamientos de hasta 40 duelos guardados
en cinco categorías relativas al rival. Para los monstruos se transfieren como
preferencias iniciales de persecución, concentración, separación y flanqueo.
Es una aproximación, ya que el jugador nunca controla directamente a la horda.
Las nuevas oleadas guardan movimientos humanos y decisiones de ambos equipos.
La aliada también recibe ejemplos de la política de apoyo durante las prácticas.
La horda recibe demostraciones de coordinación basadas en la separación de los
héroes, su vida y la proximidad de los monstruos a distancia.

El aprendizaje por refuerzo utiliza Q-learning tabular y recompensas opuestas
para la horda y el equipo. Se consideran la vida de ambos héroes, las caídas,
los rescates, las bajas y el resultado. La práctica usa combates abreviados con
el motor real y sin renderizado. Alterna rivales de reglas y copias congeladas
en duelo. En cooperativo se entrenan a la vez aliada y horda. Los candidatos
se evalúan por separado manteniendo fijo el otro bando. Para activarse deben
mejorar la media y superar o igualar el número de escenarios en que retroceden.
Los resultados de simulación no garantizan mejoras contra jugadores humanos.

Las transiciones se guardan en data/matches/encounters.sqlite3 al terminar
cada oleada o duelo táctico. La cola se procesa al terminar la partida o abrir
el juego. Consulta data/matches/practice.log. Cada rol tiene un puntero
*-active.txt y otro *-draft.txt. Las versiones JSON incluyen las tablas y
el informe de evaluación. El juego conserva la versión cargada durante la oleada.

Para practicar manualmente con el juego cerrado, o medir los modelos activos
en escenarios nuevos sin entrenarlos, usa respectivamente:

```powershell
.\venv\Scripts\python.exe -m ai.training.hybrid --rounds 8 --batch 16 --games 24 --workers 4 --seed 12345
.\venv\Scripts\python.exe -m ai.training.hybrid --benchmark --games 48 --seed 400012
```

### PPO de duelo

El motor simula 60 pasos por segundo. El entorno usa 216 acciones (9 movimientos,
disparo, escudo, paredes y gestión de armas) y 176 valores de observación. Incluye hasta seis
proyectiles enemigos cercanos, los objetos, los muros y la burbuja visible del
oponente. La carga privada del rival y sus temporizadores quedan fuera.

Al terminar se guardan acciones, observaciones, vida final, modelo y estadísticas
en data/matches/duels.sqlite3. El JSONL anterior se conserva aparte por su
formato de ocho valores. El rival de reglas ajusta su distancia según la frecuencia
de disparo y movimiento de las últimas ocho partidas. Usa el resultado del duelo
y la diferencia de vida para experimentar con distancia, frecuencia de cambios
de dirección y umbral de uso de paredes.

El juego inicia entrenamiento en CPU en segundo plano al terminar una ronda.
Cada duelo terminado crea una tarea en SQLite. Un proceso las atiende por orden,
incluso si cierras la ventana. Si se interrumpe, al abrir el juego se reanuda la cola.
Consulta data/matches/training.log. Evita lanzar entrenamientos manuales simultáneos.

El actor de PPO primero imita por aprendizaje supervisado hasta 8192 ejemplos
compatibles de las últimas cinco partidas. Después genera nuevas experiencias
contra un rival que muestrea acciones de las cinco
últimas partidas en situaciones similares de dirección, distancia, línea de tiro
y escudo. Las victorias humanas aportan el doble de muestras al perfil del rival.
Cada actualización automática entrena 2048 pasos. Para entrenar sin ventana:

```powershell
.\venv\Scripts\python.exe -m ai.training.train --steps 100000 --resume
.\venv\Scripts\python.exe -m ai.training.train --mode human --resume --games 10
.\venv\Scripts\python.exe -m ai.training.train --mode self --resume
.\venv\Scripts\python.exe -m unittest discover -s tests -v
```

El modo self usa una copia congelada del campeón. Sin campeón o sin historial
en el modo correspondiente se usa el rival de reglas. Cada versión conserva un ZIP
y un informe JSON en models/cover. candidate.txt apunta al último intento para continuar
con --resume. active.txt identifica al campeón que se carga al iniciar la ronda.
En ausencia de campeón PPO se usa la política táctica sobre el rival de reglas.
Cuando hay campeón, el entrenamiento automático también alterna episodios
contra su copia congelada y contra el agente de reglas.

La evaluación compara en los mismos mapas la media del resultado (+1, 0 o -1)
más la diferencia de HP dividida entre 200. Se juega contra reglas y, en modo
human con historial, también contra el perfil humano. Se exige mejorar al menos
una media sin empeorar ninguna. Por defecto se usan cuatro partidas por rival.
La evaluación corta puede ser ruidosa. Para restaurar una versión compatible,
escribe su nombre de archivo ZIP en active.txt y candidate.txt con el juego cerrado.
Los modelos anteriores de 18, 36 y 108 acciones son incompatibles y se conservan aparte.
