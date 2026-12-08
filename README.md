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

## Formato de configuracion

Edita el JSON del panel izquierdo:

```json
{
  "memory": { "counter": 0 },
  "processors": [
    {
      "name": "P0",
      "program": "LOAD R0, counter\nADD R0, R0, 1\nSTORE counter, R0\nHALT"
    }
  ]
}
```

Las direcciones de memoria son nombres y deben inicializarse en `memory`. Los procesadores tienen ocho registros privados (`R0`-`R7`), inicializados a cero. Las instrucciones no distinguen mayusculas de minusculas; `;` inicia un comentario hasta el fin de linea.

| Instruccion | Forma | Efecto |
| --- | --- | --- |
| `LOAD` | `LOAD registro, direccion` | Copia una celda compartida al registro. |
| `STORE` | `STORE direccion, registro` | Copia un registro a una celda compartida. |
| `ADD` | `ADD destino, operando1, operando2` | Suma dos registros o enteros y guarda el resultado. |
| `SUB` | `SUB destino, operando1, operando2` | Resta el segundo operando al primero. |
| `HALT` | `HALT` | Finaliza el programa; debe ser la ultima instruccion. |

Cada programa debe terminar con `HALT`. Las direcciones deben existir en la memoria inicial. Los valores son enteros de precision arbitraria de Python.

## Modelo y limitaciones

Cada paso completa una instruccion antes de que pueda ejecutarse otro procesador. El usuario controla el intercalado. Todos los procesadores acceden directamente a la memoria comun: no hay caches, latencias, ejecucion simultanea, instrucciones atomicas ni instrucciones de salto. El ejemplo por defecto ilustra una actualizacion perdida cuando ambos procesadores leen el mismo valor antes de escribir.

El nucleo Python vive en `public/python/machine.py` y es independiente de Vue. `public/worker.js` lo carga con Pyodide y maneja los mensajes del simulador. La interfaz se compila como sitio estatico con Vite.
