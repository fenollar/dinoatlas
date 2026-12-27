# DinoAtlas (plugin de QGIS)

https://doi.org/10.5281/zenodo.25690335

Explora los fósiles de dinosaurios y la forma de la Tierra en cada época del Mesozoico, directamente en QGIS.

*Explore dinosaur fossils and the shape of the Earth in each age of the Mesozoic, right inside QGIS.*

## Autores / Authors

- **Alejandro Fenollar Rueda**
- **Daniel Ibarra Marinas**

## Qué hace / What it does

- **Deslizador de tiempo** por los 26 pisos geológicos, del Carniense (Triásico superior) al Maastrichtiense (final del Cretácico), con botón de reproducir.
- **Costas antiguas** de cada piso (GPlates Web Service, modelo PALEOMAP).
- **Fósiles en su posición antigua**, coloreados por gran grupo: terópodos, saurópodos, ornitópodos, tireóforos, ceratopsios…
- **Grupo dominante** por hexágonos.
- **Nombres** de continentes y mares antiguos: Pangea, Laurasia, Gondwana, Laramidia, Mar de Tetis…
- **Ficha al hacer clic**: datos del fósil y del yacimiento, resumen e imagen de Wikipedia con su autor y licencia.
- Interfaz en **español e inglés**.

## Uso / Usage

1. Abre el panel con el botón de DinoAtlas de la barra de herramientas.
2. La primera vez, pulsa **Descargar / actualizar datos**. Tarda unos minutos; los datos se guardan en un GeoPackage dentro de tu perfil de QGIS.
3. Mueve el deslizador o pulsa **Reproducir**, y haz clic en los fósiles o los hexágonos.

## Datos y créditos / Data and credits

- Registros de fósiles: [Paleobiology Database](https://paleobiodb.org).
- Paleogeografía: [GPlates Web Service](https://gwsdoc.gplates.org) (EarthByte), modelo PALEOMAP (C. R. Scotese).
- Imágenes: Wikipedia / Wikimedia Commons; cada imagen muestra su autor y licencia.
- Los registros reflejan dónde se ha excavado más, no solo dónde vivían más dinosaurios.
- Las edades de los pisos son aproximadas, según la tabla cronoestratigráfica internacional.

Plugin no oficial, sin relación con estos proyectos.

## Licencia / Licence

GPL v2 o posterior. Ver [LICENSE](LICENSE).
