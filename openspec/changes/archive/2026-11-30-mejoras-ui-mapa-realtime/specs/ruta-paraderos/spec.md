# Spec Delta

## MODIFIED Requirements

### Requirement: Catálogo de 32 paraderos ordenados

El sistema SHALL exponer un catálogo de exactamente 32 paraderos, numerados del 1 al 32 en orden creciente a lo largo de la Av. Universitaria, cada uno con número, nombre oficial, distrito y coordenadas `lat` y `lng`. Los extremos y las aproximaciones intermedias se detallan en escenarios; la numeración, los nombres y los distritos SHALL permanecer sin cambios.

#### Scenario: Consulta del catálogo completo

- **WHEN** se consulta el catálogo de paraderos
- **THEN** se devuelven 32 registros numerados del 1 al 32, sin huecos ni duplicados, con los nombres y distritos definidos en esta especificación y un par `lat`/`lng` por registro

#### Scenario: Nomenclatura de la ruta

- **WHEN** se consultan los registros 1 al 32 del catálogo
- **THEN** sus nombres son, en orden: 1 Av. La Paz / Costanera (San Miguel); 2 Av. Bertolotto (San Miguel); 3 Av. La Marina (San Miguel - Plaza San Miguel); 4 Av. Bolívar / PUCP (San Miguel / Pueblo Libre); 5 Av. Mariano Cornejo (Pueblo Libre / Cercado); 6 Av. Venezuela / UNMSM (Cercado - Ciudad Universitaria); 7 Av. Colonial / Óscar R. Benavides (Cercado de Lima); 8 Av. Argentina (Cercado de Lima); 9 Puente Bella Unión / Morales Duárez (Cercado / SMP); 10 Av. Perú (San Martín de Porres); 11 Óvalo José Granda (San Martín de Porres); 12 Av. Germán Aguirre (San Martín de Porres); 13 Av. Tomás Valle (SMP / Los Olivos); 14 Av. Angélica Gamarra (SMP / Los Olivos); 15 Av. Antúnez de Mayolo (Los Olivos); 16 Av. Carlos Izaguirre (Los Olivos); 17 Av. Los Alisos (Los Olivos); 18 Av. Naranjal (Los Olivos / SMP); 19 Av. Marañón (Los Olivos); 20 Av. Metropolitana (Comas / SMP); 21 Av. México (Comas); 22 Av. 22 de Agosto (Comas - Parque Sinchi Roca); 23 Av. Los Ángeles (Comas - Mallplaza); 24 Av. Víctor Andrés Belaúnde (Comas); 25 Av. Micaela Bastidas / Retablo (Comas); 26 Av. Jamaica (Comas); 27 Av. Sangarará (Comas); 28 Av. Los Incas (Comas); 29 Av. San Carlos (Comas); 30 Av. San Felipe (Comas); 31 Av. Chimpu Ocllo (Carabayllo - Terminal Norte); 32 Av. Manuel Prado / Km 22 (Carabayllo - Fin Norte)

#### Scenario: Coordenadas de los extremos

- **WHEN** se consultan los registros 1 y 32 del catálogo
- **THEN** sus coordenadas son `[-12.0846, -77.0928]` y `[-11.8689, -77.0324]` respectivamente

## ADDED Requirements

### Requirement: Coordenadas disponibles para las vistas

El sistema SHALL entregar a las vistas web, junto a cada paradero, sus coordenadas `lat` y `lng` para que el cliente pueda ubicar los marcadores sin consultar otra fuente.

#### Scenario: Datos recibidos por el panel del chofer
- **WHEN** se abre `/control-turno`
- **THEN** la página contiene los 32 pares `lat`/`lng` asociados a su número de paradero

#### Scenario: Consistencia con el catálogo
- **WHEN** se comparan las coordenadas recibidas por la vista con las del catálogo
- **THEN** son idénticas para los 32 paraderos
