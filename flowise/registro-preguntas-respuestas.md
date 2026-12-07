# Registro de preguntas y respuestas de prueba del RAG (Flowise)

Chatflow: FILARBOT (Conversational Retrieval QA Chain, Groq, Faiss con 32 fragmentos de `rag-docs/`, embeddings de Google Gemini). Fecha: 6 de diciembre de 2026.

| # | Pregunta | Respuesta del agente (resumen) | Evaluación |
|---|---|---|---|
| 1 | ¿Qué problema resuelve el sistema? | Corrige la falta de instrumentación y control de la extrusora artesanal: regula la temperatura en lazo cerrado y evita el arranque con material frío. Menciona filamento de 1,75 ± 0,05 mm. | Correcta. Matiz: el diámetro es un objetivo, aún no una medición. |
| 2 | ¿Cuánto cuesta implementar la solución? | 1.694.000 COP. | Parcial: es el total con mano de obra. El informe da 974.000 COP para el prototipo (812.000 de subtotal más 20 % de contingencia). Se agregó un resumen explícito al documento 02. |
| 3 | ¿Qué predice la regresión y qué tan bien lo hace? | Predice la temperatura de la zona 1 en función del tiempo de calentamiento; indica que solo se evaluó con datos simulados y que la precisión con datos reales no está confirmada. | Correcta; no inventa métricas. |
| 4 | ¿Qué marca es el gabinete? (dato no documentado) | "Este dato todavía no está confirmado en la documentación técnica de FILARPET." | Correcta: reconoce la ausencia de información. |

Acción derivada: volver a procesar el documento 02 en la Document Store y repetir la pregunta 2.

## Repetición de la pregunta 2 tras actualizar el documento 02
Pregunta: ¿Cuánto cuesta implementar la solución?
Respuesta del agente (consulta a la API de Flowise): 974.000 COP para el prototipo (materiales, PCB y 20 % de contingencia); con la mano de obra de ingeniería (72 h a 80.000 COP) el total es 1.694.000 COP; la infraestructura cloud en producción está pendiente de cotizar.
Evaluación: correcta y consistente con el informe. Además la respuesta incluye los documentos fuente recuperados.

## Pruebas del agente de N8N (6 de diciembre de 2026, n8n 2.49.9)
| Pregunta | Resultado |
|---|---|
| ¿Cuánto cuesta el proyecto? | Correcto: 974.000 COP el prototipo y 1.694.000 COP con mano de obra |
| ¿Qué temperatura tienen las dos zonas? | Correcto: lectura en vivo de cada zona por separado |
| ¿Qué R² obtuvo la regresión? | Aclara que solo hay datos simulados y no da cifra |
| ¿Diámetro medido en pruebas reales? | Indica que no está confirmado |
| ¿Cómo se verificó? | Correcto tras actualizar el índice: sensores, interfaz y datos a temperatura ambiente |

Observación: al listar los sensores verificados, el agente puede incluir el de RPM, que todavía devuelve 0.
