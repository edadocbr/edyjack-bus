# interfaz-web Specification

## Purpose

Define la experiencia web compartida de la demostración: rutas HTML operables desde cualquier navegador de la red local y un canal en tiempo real que sobrevive a cortes de conexión sin configuración manual.

## Requirements

### Requirement: Rutas HTML de operación

El sistema SHALL responder a `GET /` con una redirección a `/control-turno` y SHALL servir las vistas `/puerta-delantera`, `/puerta-trasera`, `/control-turno` y `/pasajeros` como páginas HTML que comparten una barra de navegación superior con enlaces a todas ellas y a `/dashboard`.

#### Scenario: Acceso inicial al sistema
- **WHEN** un operador abre la raíz del servidor
- **THEN** es redirigido a `/control-turno` y ve la barra de navegación superior

#### Scenario: Acceso desde la segunda laptop
- **WHEN** un operador abre `http://<IP_LAPTOP_1>:8000/puerta-trasera` desde otra laptop de la red
- **THEN** recibe la vista trasera sin depender del nombre `localhost`

#### Scenario: Enlace al módulo de IA
- **WHEN** se inspecciona la barra de navegación de cualquiera de las cuatro vistas
- **THEN** existe un enlace visible hacia `/dashboard`

### Requirement: Conexión WebSocket derivada del host de la página

El cliente web SHALL construir la URL del canal `/ws/bus` a partir de `window.location.host`, sin alojar un nombre de host o puerto fijo, de modo que la misma página funcione en `localhost:8000` y en `http://<IP_LAPTOP_1>:8000`.

#### Scenario: Servidor en la laptop local
- **WHEN** la página se abre en `http://localhost:8000/puerta-delantera`
- **THEN** el cliente intenta conectarse a `ws://localhost:8000/ws/bus`

#### Scenario: Servidor accedido por IP de red
- **WHEN** la página se abre en `http://192.168.1.10:8000/puerta-trasera`
- **THEN** el cliente intenta conectarse a `ws://192.168.1.10:8000/ws/bus`

### Requirement: Reconexión automática del canal

El cliente web SHALL detectar la pérdida de la conexión WebSocket, reintentar la conexión automáticamente y volver a mostrar el estado recibido en el mensaje inicial `estado_actual` sin exigir una recarga manual de la página.

#### Scenario: Caída temporal del servidor
- **GIVEN** una vista con el canal conectado
- **WHEN** se corta la conexión WebSocket y después el servidor vuelve a estar disponible
- **THEN** el cliente se reconecta y restaura el estado del turno con el primer mensaje recibido

#### Scenario: Indicador de conexión
- **WHEN** el canal está desconectado
- **THEN** la interfaz muestra que la sincronización está temporalmente interrumpida
