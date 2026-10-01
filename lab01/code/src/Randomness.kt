import kotlin.math.ln
import kotlin.math.max
import kotlin.math.min

data class RepetitionResult(val fraction: Double, val lag: Int, val penalty: Double)

data class RandomnessCharacteristics(
    val count: Int,
    val mean: Double,
    val variance: Double,
    val entropy: Double?,
    val differenceEntropy: Double?,
    val repetition: RepetitionResult?,
    val score: Double?
)

fun arithmeticMean(values: IntArray): Double {
    require(values.isNotEmpty()) { "Последовательность пуста." }
    return values.sumOf { it.toDouble() } / values.size
}

// Дисперсия с делением на n.
fun populationVariance(values: IntArray): Double {
    val mean = arithmeticMean(values)
    return values.sumOf { (it - mean) * (it - mean) } / values.size
}

// Энтропия, приведённая к диапазону от 0 до 1.
fun normalizedEntropy(values: IntArray, alphabetSize: Int): Double? {
    require(alphabetSize >= 2) { "Алфавит должен содержать хотя бы два значения." }
    if (values.size < 2) return null
    val counts = values.toList().groupingBy { it }.eachCount()
    require(counts.size <= alphabetSize) { "Число разных значений превышает размер алфавита." }
    val entropy = -counts.values.sumOf {
        val p = it.toDouble() / values.size
        p * ln(p)
    }
    return max(0.0, entropy / ln(min(alphabetSize, values.size).toDouble())).coerceAtMost(1.0)
}

// Без разностей последовательность 0, 1, ..., 9 получила бы хороший балл.
fun differenceEntropy(values: IntArray, alphabetSize: Int): Double? {
    require(alphabetSize >= 2) { "Алфавит должен содержать хотя бы два значения." }
    if (values.size < 3) return null
    val differences = IntArray(values.size - 1) { i ->
        Math.floorMod(values[i + 1] - values[i], alphabetSize)
    }
    return normalizedEntropy(differences, alphabetSize)
}

// Ищем повторение последовательности со сдвигом. Проверяем до 32 сдвигов.
fun repetitionPenalty(
    values: IntArray,
    alphabetSize: Int,
    maxLag: Int = 32
): RepetitionResult? {
    require(alphabetSize >= 2) { "Алфавит должен содержать хотя бы два значения." }
    require(maxLag >= 1) { "Максимальный сдвиг должен быть положительным." }
    if (values.size < 2) return null
    var bestFraction = 0.0
    var bestLag = 1
    for (lag in 1..min(maxLag, values.size / 2)) {
        var matches = 0
        for (i in 0 until values.size - lag) {
            if (values[i] == values[i + lag]) matches++
        }
        val fraction = matches.toDouble() / (values.size - lag)
        if (fraction > bestFraction) {
            bestFraction = fraction
            bestLag = lag
        }
    }
    val baseline = 1.0 / alphabetSize
    val penalty = max(0.0, (bestFraction - baseline) / (1.0 - baseline))
    return RepetitionResult(bestFraction, bestLag, penalty.coerceIn(0.0, 1.0))
}

// Формулу итоговой оценки можно поменять здесь.
fun randomnessScore(entropy: Double?, differences: Double?, repetition: Double?): Double? {
    if (entropy == null || differences == null || repetition == null) return null
    return (100.0 * minOf(entropy, differences, 1.0 - repetition)).coerceIn(0.0, 100.0)
}

// Собираем все характеристики одной последовательности.
fun analyzeSequence(values: IntArray, range: IntRange, maxLag: Int = 32): RandomnessCharacteristics {
    require(values.isNotEmpty()) { "Последовательность пуста." }
    require(values.all { it in range }) { "Все числа должны лежать в диапазоне $range." }
    val alphabetSize = range.last - range.first + 1
    val entropy = normalizedEntropy(values, alphabetSize)
    val differences = differenceEntropy(values, alphabetSize)
    val repetition = repetitionPenalty(values, alphabetSize, maxLag)
    return RandomnessCharacteristics(
        values.size, arithmeticMean(values), populationVariance(values),
        entropy, differences, repetition,
        randomnessScore(entropy, differences, repetition?.penalty)
    )
}
