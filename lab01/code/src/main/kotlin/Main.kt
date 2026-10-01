import java.io.File
import java.util.Locale
import java.util.Random
import kotlin.system.exitProcess

// Параметры для обычного запуска.
private const val N = 10_000
private const val SEED = 42L
private const val TABLE_FILE = "data/random-digits.txt"

data class Sample(val name: String, val values: IntArray, val range: IntRange) {
    val characteristics = analyzeSequence(values, range)
}

private fun formatted(value: Double?, precision: Int = 4): String =
    value?.let { String.format(Locale.ROOT, "%.${precision}f", it) } ?: "—"

private fun printComparison(samples: List<Sample>) {
    val labelWidth = 19
    val cellWidth = 14
    fun row(label: String, cells: List<String>) {
        println(label.padEnd(labelWidth) + cells.joinToString("") { it.padStart(cellWidth) })
    }
    row("Способ / разряды", samples.map { it.name })
    println("-".repeat(labelWidth + cellWidth * samples.size))
    for (i in 0 until minOf(10, samples.minOf { it.values.size })) {
        row((i + 1).toString(), samples.map { it.values[i].toString() })
    }
    if (samples.any { it.values.size > 10 }) println("Показаны первые 10 чисел каждого столбца.")
    println("-".repeat(labelWidth + cellWidth * samples.size))
    row("Размер n", samples.map { it.values.size.toString() })
    row("Среднее", samples.map { formatted(it.characteristics.mean) })
    row("Дисперсия (1/n)", samples.map { formatted(it.characteristics.variance) })
    row("Энтропия U", samples.map { formatted(it.characteristics.entropy) })
    row("Энтропия разн. D", samples.map { formatted(it.characteristics.differenceEntropy) })
    row("Штраф повторов R", samples.map { formatted(it.characteristics.repetition?.penalty) })
    row("Сдвиг повтора", samples.map { it.characteristics.repetition?.lag?.toString() ?: "—" })
    row("Оценка Q / 100", samples.map { formatted(it.characteristics.score, 2) })
    println("Чем больше Q, тем лучше. Это не вероятность. Для n < 3 оценка не считается.")
}

fun exampleSamples(): List<Sample> = listOf(
    Sample("0..9", IntArray(10) { it }, 0..9),
    Sample("(1,9) x 5", IntArray(10) { if (it % 2 == 0) 1 else 9 }, 0..9)
)

private fun saveResults(samples: List<Sample>) {
    val directory = File("results")
    require(directory.isDirectory || directory.mkdirs()) { "Не удалось создать ${directory.path}." }
    directory.resolve("sequences.csv").bufferedWriter(Charsets.UTF_8).use { writer ->
        writer.appendLine("index,table_1,table_2,table_3,algorithm_1,algorithm_2,algorithm_3")
        for (i in samples.first().values.indices) {
            writer.appendLine("${i + 1}," + samples.joinToString(",") { it.values[i].toString() })
        }
    }
    val examples = exampleSamples()
    directory.resolve("summary.csv").bufferedWriter(Charsets.UTF_8).use { writer ->
        writer.appendLine("sequence,n,mean,variance,entropy,difference_entropy,repetition_penalty,lag,score")
        for (sample in samples + examples) {
            val s = sample.characteristics
            val numbers = listOf(s.mean, s.variance, s.entropy, s.differenceEntropy, s.repetition?.penalty)
            val quotedName = "\"" + sample.name.replace("\"", "\"\"") + "\""
            writer.appendLine("$quotedName,${s.count}," + numbers.joinToString(",") { it?.toString() ?: "" } +
                ",${s.repetition?.lag ?: ""},${s.score ?: ""}")
        }
    }
    println("Числа и оценки сохранены в results/.")
}

private fun autoMode(count: Int) {
    require(count > 0) { "Количество чисел должно быть положительным." }
    val table = DigitTable(File(TABLE_FILE))
    val random = Random(SEED)
    // Заполняем столбцы по очереди: 1, 2 и 3 разряда.
    val tabular = (1..3).map { digits ->
        Sample("Табл. $digits", generateTabularSequence(count, digits, table), numberRange(digits))
    }
    val algorithmic = (1..3).map { digits ->
        Sample("Алг. $digits", generateAlgorithmicSequence(count, digits, random), numberRange(digits))
    }
    val samples = tabular + algorithmic
    println("n=$count, seed=$SEED. Диапазоны: 0..9, 10..99, 100..999.")
    printComparison(samples)
    saveResults(samples)
}

private fun errorArgument(message: String): Nothing = throw IllegalArgumentException(message)

private fun readRequiredLine(): String = readLine() ?: errorArgument("Ввод завершён раньше времени.")

private fun promptInt(prompt: String, isValid: (Int) -> Boolean): Int {
    while (true) {
        print(prompt)
        val value = readRequiredLine().trim().toIntOrNull()
        if (value != null && isValid(value)) return value
        println("Некорректное значение. Повторите ввод.")
    }
}

private fun manualMode() {
    val digits = promptInt("Количество разрядов (1, 2 или 3): ") { it in 1..3 }
    val range = numberRange(digits)
    val count = promptInt("Количество чисел (> 0): ") { it > 0 }
    println("Введите $count целых чисел из $range, разделяя пробелами или переводами строк.")
    val values = ArrayList<Int>()
    while (values.size < count) {
        print("${values.size}/$count > ")
        val line = readRequiredLine().trim()
        if (line.isEmpty()) continue
        val parsed = line.split(Regex("\\s+")).map { it.toIntOrNull() }
        if (parsed.any { it == null || it !in range }) {
            println("Строка отклонена: нужны целые числа из $range.")
        } else if (parsed.size > count - values.size) {
            println("Строка отклонена: осталось ввести ${count - values.size} чисел.")
        } else {
            values.addAll(parsed.filterNotNull())
        }
    }
    printComparison(listOf(Sample("Вручную", values.toIntArray(), range)))
}

private fun printHelp() {
    println("""
        ./gradlew -q --console=plain run                         — меню
        ./gradlew -q --console=plain run --args="auto [N]"       — автоматический режим
        ./gradlew -q --console=plain run --args="manual"         — ручной ввод
        ./gradlew -q --console=plain run --args="examples"       — примеры из задания
        N — необязательное количество, по умолчанию 10000.
    """.trimIndent())
}

fun main(args: Array<String>) {
    try {
        val mode = args.firstOrNull() ?: run {
            println("1 — автоматическое заполнение; 2 — ручной ввод; 3 — примеры; 0 — выход.")
            when (promptInt("Режим: ") { it in 0..3 }) {
                0 -> return
                1 -> "auto"
                2 -> "manual"
                else -> "examples"
            }
        }
        when (mode) {
            "auto" -> {
                require(args.size <= 2) { "Использование: auto [количество]" }
                val count = if (args.size == 2) {
                    args[1].toIntOrNull() ?: errorArgument("Введите целое количество чисел.")
                } else N
                autoMode(count)
            }
            "manual", "examples", "--help", "-h" -> {
                require(args.size <= 1) { "Режим $mode не принимает параметров." }
                when (mode) {
                    "manual" -> manualMode()
                    "examples" -> printComparison(exampleSamples())
                    else -> printHelp()
                }
            }
            else -> errorArgument("Неизвестный режим: $mode. Используйте --help.")
        }
    } catch (e: IllegalArgumentException) {
        System.err.println("Ошибка: ${e.message}")
        exitProcess(1)
    } catch (e: java.io.IOException) {
        System.err.println("Ошибка чтения или записи: ${e.message}")
        exitProcess(1)
    }
}
