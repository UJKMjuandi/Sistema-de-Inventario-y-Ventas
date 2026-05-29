#import "../format/lab-format.typ": (
  buildPageHeader, reportPreamble, sectionBlock, tableBorderWidth, tableContents, cliBlock
)

#show heading.where(level: 1): set text(size: 10pt)
#show heading.where(level: 2): set text(size: 9pt)

#let courseName = "Pruebas de Software"
#let memberList = (
  "Noa Camino Yenaro Joel",
  "Valdivia Segovia Ryan Fabian",
  "Gutierrez Ccama Juan Diego",
)
#let labTitle = "Manual Rapido - Sistema de Inventario y Ventas"
#let labNumber = "05"
#let instructorName = "Prof. Robert Arisaca / Prof. Diego Iquira / Prof. Lino Pinto"

#set text(font: "Lato", size: 11pt)
#set page(
  paper: "a4",
  margin: (
    top: 6cm,
    bottom: 2.54cm,
    left: 1.9cm,
    right: 1.9cm,
  ),
  header: buildPageHeader(),
  header-ascent: 5%,
)
#set document(
  title: upper[#courseName - Laboratorio #labNumber],
)

#reportPreamble(
  courseName,
  memberList,
  labTitle,
  labNumber,
  instructorName,
  semCode: "VII",
)

#sectionBlock(
  [MANUAL RAPIDO DE USO],
  [
    #show heading: set text(weight: "bold")
    #set par(justify: true)

    = EJECUCION

    Requisitos:
    - Python 3.12 o superior
    - Dependencias: `python -m pip install -r requirements.txt`

    Comando de ejecucion:
    #cliBlock("python src/main.py")
    #cliBlock("Se crea automaticamente la BD SQLite: inventario_ventas.db")

    == Flujo Basico

    1. Seleccionar opcion `1` para registrar productos.
    2. Seleccionar opcion `2` para reabastecer stock.
    3. Seleccionar opcion `3` para registrar una venta.
    4. Seleccionar opcion `4` para revisar inventario.
    5. Seleccionar opcion `5` para revisar ventas y total vendido.

    == Datos Validos de Ejemplo

    #table(
      align: center + horizon,
      stroke: tableBorderWidth + black,
      columns: (1.8fr, 2.2fr),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Campo]),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Ejemplo Valido]),

      tableContents[Codigo], tableContents[`100`],
      tableContents[Nombre producto], tableContents[`"Arroz Extra"`],
      tableContents[Precio], tableContents[`10.50`],
      tableContents[Stock], tableContents[`20`],
      tableContents[Cliente], tableContents[`"Ana Ruiz"`],
      tableContents[Cantidad venta], tableContents[`2`],
      tableContents[Descuento], tableContents[`5`],
    )

    == Restricciones Principales

    - Codigo: `1..999999`
    - Nombre de producto: obligatorio, `3..60` caracteres
    - Precio: `0.01..100000.00`
    - Stock inicial: `0..10000`
    - Cantidad de venta: entero `>= 1`
    - Descuento: `0..100`
    - Cliente: obligatorio, minimo 3 caracteres

    == Manejo de Errores

    El sistema controla errores con validaciones y mensajes de negocio. Si el usuario ingresa un valor invalido, el programa no se detiene; solo muestra el error y permite continuar operando.

    == Ejecucion de Pruebas

    #cliBlock("python -m pytest -q")
    #cliBlock("32 passed, 1 warning in 0.37s")
  ],
)
