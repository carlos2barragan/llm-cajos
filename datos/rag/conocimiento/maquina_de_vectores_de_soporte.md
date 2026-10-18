# Máquina de vectores de soporte

Una máquina de vectores de soporte (SVM, por sus siglas en inglés) es un algoritmo de aprendizaje supervisado usado sobre todo para clasificación. Fue desarrollado principalmente por Vladimir Vapnik y sus colaboradores en los años 90 y fue uno de los métodos más populares antes del auge del aprendizaje profundo.

## La idea del margen máximo

Si dos clases de puntos se pueden separar con una línea (o un hiperplano en más dimensiones), hay infinitas líneas posibles. La SVM elige la que deja el mayor margen, es decir, la mayor distancia hasta los puntos más cercanos de cada clase. Esos puntos que tocan el margen se llaman vectores de soporte, y son los únicos que determinan la frontera: el resto de los datos podría moverse sin cambiar el resultado. Un margen amplio suele generalizar mejor.

## Margen blando

Los datos reales rara vez se separan perfectamente. La versión de margen blando permite algunos errores y los penaliza con un parámetro C: un C grande castiga mucho los errores y ajusta más los datos; un C pequeño tolera más errores a cambio de un margen más amplio.

## El truco del núcleo

Cuando las clases no se separan con una línea, la SVM puede proyectar los datos a un espacio de más dimensiones donde sí sean separables. El truco del núcleo (kernel) permite hacerlo sin calcular esa proyección, usando solo una función que mide la similitud entre pares de puntos. Los núcleos más usados son el lineal, el polinómico y el de base radial (RBF o gaussiano).

## Usos y limitaciones

Funcionan muy bien con conjuntos de datos pequeños o medianos y con muchas variables, como en clasificación de textos o bioinformática. Su coste crece mucho con el número de ejemplos, no dan probabilidades directamente y requieren elegir bien el núcleo y sus parámetros. También existe una versión para regresión (SVR).
