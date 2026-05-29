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
#let labTitle = "Guerra de Testers - Caso 9: Sistema de Inventario y Ventas"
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
  [DOCUMENTO TECNICO],
  [
    #show heading: set text(weight: "bold")
    #set par(justify: true)

    = DATOS GENERALES

    *Nombre del sistema:* Sistema de Inventario y Ventas

    *Descripcion:* Aplicacion de consola en Python para registrar productos, gestionar stock, registrar ventas con descuento y emitir reportes de inventario y ventas acumuladas.

    *Tecnologia:* Python 3.13 + SQLite3 + Pytest

    *Persistencia:* Base de datos local `inventario_ventas.db` creada automaticamente al iniciar.

    == Validaciones y Restricciones Implementadas

    - `1 <= codigo <= 999999`
    - `3 <= len(nombre) <= 60` y campo obligatorio
    - `0.01 <= precio <= 100000.00`
    - `0 <= stock <= 10000`
    - Cantidad de venta: entero y `cantidad >= 1`
    - No se puede vender mas de lo disponible en stock
    - Descuento de venta: `0 <= descuento <= 100`
    - Nombre de cliente obligatorio y minimo 3 caracteres
    - Manejo de errores por `try/except` para evitar cierre inesperado del sistema

    == Parte Obligatoria de Testing

    === Casos PE (Particion de Equivalencia)

    #table(
      align: center + horizon,
      stroke: tableBorderWidth + black,
      columns: (0.9fr, 2.2fr, 1.4fr, 1.4fr),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Clase]),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Caso]),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Entrada]),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Resultado]),

      tableContents[Valida],
      tableContents[Registro de producto correcto],
      tableContents[`(100, "Arroz Extra", 10.50, 20)`],
      tableContents[Correcto],

      tableContents[Invalida],
      tableContents[Codigo repetido],
      tableContents[`codigo=100` duplicado],
      tableContents[Error],

      tableContents[Invalida],
      tableContents[Nombre vacio],
      tableContents[`"   "`],
      tableContents[Error],

      tableContents[Invalida],
      tableContents[Precio no numerico],
      tableContents[`"abc"`],
      tableContents[Error],

      tableContents[Valida],
      tableContents[Venta con stock suficiente],
      tableContents[`cantidad=2, stock=5`],
      tableContents[Correcto],

      tableContents[Invalida],
      tableContents[Venta supera stock],
      tableContents[`cantidad=4, stock=3`],
      tableContents[Error],

      tableContents[Invalida],
      tableContents[Cliente vacio],
      tableContents[`"  "`],
      tableContents[Error],
    )

    === Casos AVL (Analisis de Valores Limite)

    #table(
      align: center + horizon,
      stroke: tableBorderWidth + black,
      columns: (1.6fr, 1.6fr, 1.6fr),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Variable]),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Entrada]),
      table.cell(fill: rgb("#808080"), tableContents(weight: "bold", alignTo: center, color: white)[Resultado]),

      tableContents[Precio], tableContents[`0.01`], tableContents[Correcto],
      tableContents[Precio], tableContents[`100000.00`], tableContents[Correcto],
      tableContents[Precio], tableContents[`0.00`], tableContents[Error],
      tableContents[Precio], tableContents[`100000.01`], tableContents[Error],

      tableContents[Stock inicial], tableContents[`0`], tableContents[Correcto],
      tableContents[Stock inicial], tableContents[`10000`], tableContents[Correcto],
      tableContents[Stock inicial], tableContents[`-1`], tableContents[Error],
      tableContents[Stock inicial], tableContents[`10001`], tableContents[Error],

      tableContents[Cantidad venta], tableContents[`1`], tableContents[Correcto],
      tableContents[Cantidad venta], tableContents[`5 (stock=5)`], tableContents[Correcto],
      tableContents[Cantidad venta], tableContents[`0`], tableContents[Error],
      tableContents[Cantidad venta], tableContents[`6 (stock=5)`], tableContents[Error],

      tableContents[Descuento], tableContents[`0`], tableContents[Correcto],
      tableContents[Descuento], tableContents[`100`], tableContents[Correcto],
      tableContents[Descuento], tableContents[`-1`], tableContents[Error],
      tableContents[Descuento], tableContents[`101`], tableContents[Error],
    )

    == Resultado de Ejecucion de Pruebas

    #cliBlock("python -m pytest -q")
    #cliBlock("32 passed, 1 warning in 0.37s")

    == Prompts Usados para Asistencia de Codigo

    - "Implementa en Python un Sistema de Inventario y Ventas con validaciones de codigo, nombre, precio, stock y descuento."
    - "Genera pruebas Black Box aplicando Particion de Equivalencia y Analisis de Valores Limite para el sistema."
    - "Redacta documento tecnico y manual rapido en Typst siguiendo formato de laboratorio institucional."
  ],
)
