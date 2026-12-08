# MPCAT Web UI — especificacion inicial

**Estado:** borrador para validar  
**Destino previsto:** `HPCA4SE-UAB/mpcat-web-ui`

## Objetivo

Aplicacion web educativa para definir y ejecutar programas sencillos en un sistema multiprocesador de memoria compartida. El simulador empezara con un modelo deliberadamente simple y ampliara su fidelidad mediante capas independientes.

El proyecto sera independiente de RVCAT. Se toma como referencia su arquitectura de despliegue y ejecucion, no su simulador ni su modelo de procesador.

## Alcance del primer prototipo

- Sistema estatico, desplegable en GitHub Pages y ejecutable en el navegador.
- Configuracion visual de procesadores y memoria, sin exponer el JSON interno.
- Editor de programa por procesador, con numeros de linea, resaltado de instrucciones, indicacion de la siguiente linea y errores vinculados al codigo.
- Configuracion de varios procesadores, cada uno con su propio programa.
- Memoria compartida inicializada con celdas y valores.
- Registros privados por procesador.
- Lenguaje de instrucciones de alto nivel, con una primera seleccion de operaciones:
  - `LOAD`: leer una celda de memoria compartida en un registro.
  - `STORE`: escribir en memoria compartida el valor de un registro.
  - Operaciones aritmeticas basicas entre registros.
  - `HALT`: finalizar el programa de un procesador.
- Avance manual: el usuario elige un procesador y ejecuta su siguiente instruccion. Los procesadores detenidos o finalizados no avanzan.
- Vista del estado actual: instruccion y contador de programa de cada procesador, registros y memoria compartida.
- Validacion previa de programas y configuracion, con errores comprensibles para el alumnado.

### Semantica provisional de ejecucion

Cada paso ejecuta una instruccion completa de un solo procesador. La instruccion lee los valores actuales y aplica sus cambios antes del siguiente paso. Por tanto, el orden observable del sistema es el intercalado que selecciona el usuario; no hay ejecucion simultanea dentro de un paso.

Sin caches, todos los procesadores acceden directamente a la misma memoria. No se modelan latencias, fallos, sincronizacion atomica ni consistencia relajada en esta primera capa. Estas simplificaciones deben mostrarse en la interfaz o documentacion para no confundir el modelo con hardware real.

## Arquitectura propuesta

```text
Vue 3 + JavaScript
        |
        | mensajes de inicializacion, configuracion, pasos y resultados
        v
Web Worker
        |
        | Pyodide
        v
Paquete Python del simulador
```

- **Interfaz:** Vue 3 y Vite. Responsable de editar programas y configuracion, solicitar pasos y presentar el estado.
- **Ejecucion aislada:** Web Worker con Pyodide, para que la simulacion no bloquee la interfaz.
- **Nucleo Python:** paquete independiente con el analizador/validador y el modelo de maquina. No debe depender de Vue ni del DOM.
- **Protocolo del worker:** mensajes estructurados con identificador de solicitud, accion y resultado o error. El estado devuelto debe ser serializable.
- **Despliegue:** artefactos estaticos en GitHub Pages; no se requiere servidor Python en produccion.
- **Idiomas:** especificacion en espanol e interfaz organizada para poder traducirla sin mezclar textos de presentacion con la logica.

La estructura concreta de carpetas y el mecanismo de empaquetado del codigo Python se decidiran al crear el esqueleto, siguiendo el patron del repositorio de referencia solo cuando resulte conveniente.

## Capas de evolucion

1. **Nucleo minimo:** programas, configuracion, validacion, estado y ejecucion manual determinista.
2. **Experiencia de aprendizaje:** editor y ejemplos, visualizacion clara de intercalados, historial de pasos y reinicio.
3. **Concurrencia:** sincronizacion y operaciones atomicas, cuando se definan sus semanticas.
4. **Jerarquia de memoria:** latencias, caches privadas/compartidas y politicas de coherencia.
5. **Modelos avanzados:** planificadores, ejecucion superescalar u otras caracteristicas solo si los objetivos docentes lo requieren.

Cada capa debe poder probarse sin exigir las posteriores; por ejemplo, la primera debe seguir funcionando sin caches ni sincronizacion.

## Criterios de aceptacion del primer prototipo

- Se pueden configurar al menos dos procesadores, con programas distintos y memoria inicial compartida.
- El usuario puede elegir un procesador para ejecutar exactamente una instruccion.
- Los registros y la memoria se actualizan de forma determinista y son visibles despues de cada paso.
- Una escritura de un procesador es visible para otro cuando este ejecute posteriormente una lectura de esa celda.
- Un procesador en `HALT` no ejecuta mas instrucciones; se informa cuando todos han terminado.
- Los programas/configuraciones no validos producen errores visibles y no dejan el estado a medio actualizar.
- La aplicacion compilada puede publicarse como sitio estatico en GitHub Pages.

## Convenciones fijadas para el primer prototipo

- `LOAD registro, direccion`; `STORE direccion, registro`; `ADD` y `SUB` con destino y dos operandos (cada operando puede ser un registro o un entero); `HALT`.
- Ocho registros enteros privados por procesador (`R0`-`R7`), inicializados a cero; valores de precision arbitraria.
- Direcciones de memoria con nombre, inicializadas en la configuracion; no se aceptan lecturas o escrituras a direcciones desconocidas.
- Cada programa debe terminar en `HALT`; no se admiten instrucciones despues de este. No se incluyen etiquetas, saltos ni comentarios inline salvo `;`.
- El prototipo no incluye historial, persistencia ni repeticion de pasos; reiniciar vuelve a crear la maquina con la configuracion actual.
- Interfaz inicialmente en espanol, manteniendo separados los textos de interfaz y la logica para permitir traducciones.

## Decisiones para capas posteriores

Sin division, sincronizacion atomica, latencias ni politicas de memoria en el nucleo minimo. La incorporacion de estas funciones requerira definir sus semanticas docentes y su efecto sobre la ejecucion paso a paso.

## Referencia tecnica

La referencia consultada es [HPCA4SE-UAB/rvcat-web-ui](https://github.com/HPCA4SE-UAB/rvcat-web-ui). Su README describe una aplicacion estatica Vue/Vite que ejecuta un simulador Python con Pyodide dentro de un Web Worker y despliega en GitHub Pages. MPCAT reutilizaria ese patron arquitectonico, pero mantendria un nucleo, un modelo y un ciclo de desarrollo propios.
