# MPCAT Web UI

Simulador educativo, estatico y experimental de sistemas multiprocesador con memoria compartida. En este primer prototipo el usuario selecciona el procesador que ejecuta su siguiente instruccion.

## Desarrollo local

Requisitos: Node.js/npm y Python 3.

```sh
npm install
npm run dev
npm run test:python
npm run build
```

La aplicacion carga Pyodide desde su CDN en un Web Worker. Se necesita conexion a Internet para iniciar el motor y las fuentes tipograficas.

## Uso

La configuracion se edita con controles visuales: añade o quita procesadores y celdas de memoria, y asigna un valor inicial a cada celda. El formato JSON se genera internamente y no se muestra en la interfaz.

El programa se edita en la pestaña del procesador correspondiente. El editor muestra numeros de linea, resalta las instrucciones y marca la proxima instruccion que se ejecutara. Los errores de programa se muestran en la linea afectada. Si se modifica el programa o la configuracion durante una simulacion, hay que aplicar y reiniciar antes de continuar.

Las direcciones de memoria son nombres y se inicializan en el panel de configuracion. Los valores iniciales introducidos en la interfaz deben ser enteros seguros de JavaScript; durante la ejecucion, el nucleo Python admite enteros de precision arbitraria. Cada procesador tiene ocho registros privados (`R0`-`R7`), inicializados a cero. Los nombres `R0`-`R7` estan reservados y no pueden usarse como direcciones. Las instrucciones no distinguen mayusculas de minusculas; `;` inicia un comentario hasta el fin de linea.

| Forma | Efecto |
| --- | --- |
| `R0 = counter` | Lee una celda de memoria compartida y copia su valor a un registro. |
| `counter = R0` | Escribe el valor de un registro en una celda de memoria compartida. |
| `R0 = R1 + 3` | Suma registros y/o enteros y guarda el resultado en el registro destino. |
| `R0 = R0 - 1` | Resta el segundo operando (registro o entero) del primero. |
| `R0 = 5` | Asigna un entero directamente a un registro. |
| `HALT` | Finaliza el programa; debe ser la ultima instruccion. |

Cada programa debe terminar con `HALT`. Las direcciones deben existir en la memoria inicial. Cada linea de asignacion ejecuta una sola operacion; una asignacion a memoria debe tener un registro como origen.

## Modelo y limitaciones

Cada paso completa una instruccion antes de que pueda ejecutarse otro procesador. El usuario controla el intercalado. Todos los procesadores acceden directamente a la memoria comun: no hay caches, latencias, ejecucion simultanea, instrucciones atomicas ni instrucciones de salto. El ejemplo por defecto ilustra una actualizacion perdida cuando ambos procesadores leen el mismo valor antes de escribir.

El nucleo Python vive en `public/python/machine.py` y es independiente de Vue. `public/worker.js` lo carga con Pyodide y maneja los mensajes del simulador. La interfaz se compila como sitio estatico con Vite.
