# ftree.py - Hierarchijos CSV procesorius

Komandinės eilutės įrankis, kuris nuskaito CSV failus su hierarchiniais duomenimis ir išveda ASCII lentelę su pridėtu `nodes` stulpeliu, rodančiu tiesioginių vaikų skaičių kiekvienam medžio mazgui.

## Įvesties reikalavimai

- **Vienas užpildytas -d stulpelis**: Kiekvienoje eilutėje tiksliai vienas iš -d stulpelių turi būti užpildytas (po .strip())
- **Draudžiamas nodes stulpelis**: Įvestyje negali būti rezervuoto `nodes` antraštės stulpelio
- **Tvarkos reikalavimas**: Vaikai eina po tėvų, programinė rūšiavimo magija nevykdoma
- **Lapų nodes**: Giliausio (-d paskutinio) lygio eilutėms nodes nepildomas (paliekamas tuščias), ne 0

## Pavyzdžiai

### Pavyzdys 1: Duomenų bazės schema

**Įvestis (data1.csv):**
```csv
database,table,column,type,title
DB,,,,Database name
,TBL,,Table name,
,,COL1,integer,Column 1
,,COL2,string,Column 2
```

**Komanda:**
```bash
python3 ftree.py data1.csv -d database,table,column
```

**Išvestis:**
```
database | table | column | type       | title         | nodes
DB       |       |        |            | Database name | 1    
         | TBL   |        | Table name |               | 2    
         |       | COL1   | integer    | Column 1      |      
         |       | COL2   | string     | Column 2      |      
```

### Pavyzdys 2: Paprastos hierarchijos

**Įvestis (data2.csv):**
```csv
a,b,c
1,,i
,1.1,x
,1.2,y
2,,j
,2.1,z
```

**Komanda:**
```bash
python3 ftree.py data2.csv -d a,b
```

**Išvestis:**
```
a | b   | c | nodes
1 |     | i | 2    
  | 1.1 | x |      
  | 1.2 | y |      
2 |     | j | 1    
  | 2.1 | z |      
```

## Argumentai

### Privalomi
- `failas.csv` - CSV failo kelias
- `-d, --depth-columns` - Hierarchijos stulpeliai (atskirti kableliais)

### Papildomi
- `--encoding` - Failo koduotė (nutylint: utf-8-sig, palaiko BOM)
- `--delimiter` - CSV skyriklis (nutylint: kablelis). Pavyzdys: `--delimiter ";"` arba `--delimiter "\t"`
- `--na` - Tuščių reikšmių sąrašas (nutylint: tuščias tekstas). Pavyzdys: `--na ",NULL,NA,n/a"` (kablelis pradžioje reiškia tuščią reikšmę; taikoma tik -d stulpeliams, palyginimas case-sensitive)
- `--stats` - Rodyti apdorojimo statistiką

## Klaidos ir išėjimo kodai

- **0**: Sėkmė
- **1**: Įvesties/validacijos klaida
- **2**: I/O klaida (failas nerastas, koduotės problema)
- **3**: Konfigūracijos/argumentų klaida

### Klaidų pavyzdžiai

```bash
# Trūksta -d stulpelio antraštėje
ERROR: header missing columns ['missing_col'] required by -d

# Rezervuotas nodes stulpelis
ERROR: input contains reserved column 'nodes'

# Neteisingas eilutės užpildymas
ERROR: row 5: expected exactly one of ['a','b','c'] to be filled; got 2: ['a','b']

# Tvarkos pažeidimas
ERROR: row 7: child before parent (orphan entry)
```

## Dizaino sprendimai

Streaming apdorojimas su stdlib csv moduliu - O(gylis) atmintis, nepriklausomai nuo failo dydžio. Stack struktūra hierarchijos sekimui: gilesnio lygio eilutė padidina tėvo children skaitiklį. Deterministinis byte-exact išvedimas - išlaikoma įvesties eilučių tvarka, jokių rūšiavimų ar magijos.

## Testai

Projektas turi išsamų testų rinkinį:
- **Golden testai** - tiksliai atkartoja užduoties pavyzdžius (data1.csv, data2.csv)
- **Validacijos testai** - klaidų apdorojimas ir išimtiniai atvejai
- **Scenarijai** - realistiniai naudojimo atvejai

Visi testai naudoja laikinus failus ir bit-exact palyginimus.

## Reikalavimai

- Python 3.10+
- Tik standartinė biblioteka (jokių išorinių priklausomybių)