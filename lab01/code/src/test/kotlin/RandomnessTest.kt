import org.junit.jupiter.api.Test
import java.nio.file.Files
import java.util.Random
import kotlin.math.abs
import kotlin.math.ln

private var checked = 0

private fun near(actual: Double?, expected: Double, description: String) {
    check(actual != null && abs(actual - expected) < 1e-10) {
        "$description: ожидалось $expected, получено $actual"
    }
    checked++
}

private fun rejects(description: String, action: () -> Unit) {
    try {
        action()
    } catch (_: IllegalArgumentException) {
        checked++
        return
    }
    error("Не отклонено: $description")
}

class RandomnessTest {
    @Test
    fun checkAll() {
        val ascending = analyzeSequence(IntArray(10) { it }, 0..9)
        near(ascending.mean, 4.5, "Среднее 0..9")
        near(ascending.variance, 8.25, "Дисперсия 0..9")
        near(ascending.entropy, 1.0, "Частоты счётчика равномерны")
        near(ascending.differenceEntropy, 0.0, "Приращение счётчика постоянно")
        near(ascending.score, 0.0, "Счётчик не должен получать высокую оценку")

        val alternating = analyzeSequence(IntArray(10) { if (it % 2 == 0) 1 else 9 }, 0..9)
        near(alternating.mean, 5.0, "Среднее чередования")
        near(alternating.variance, 16.0, "Дисперсия чередования")
        near(alternating.entropy, ln(2.0) / ln(10.0), "Две равновероятные цифры")
        near(alternating.repetition?.penalty, 1.0, "Точный период 2")
        check(alternating.repetition?.lag == 2)
        checked++
        near(alternating.score, 0.0, "Чередование не должно получать высокую оценку")

        val constant = analyzeSequence(IntArray(100) { 7 }, 0..9)
        near(constant.variance, 0.0, "Дисперсия константы")
        near(constant.entropy, 0.0, "Энтропия константы")
        near(constant.score, 0.0, "Оценка константы")

        // Независимо вычисляемый пример: четыре нуля и четыре единицы,
        // среди семи модульных разностей три нуля и четыре единицы.
        val binary = analyzeSequence(intArrayOf(0, 0, 1, 0, 1, 1, 1, 0), 0..1, maxLag = 1)
        val expectedDifferenceEntropy = -(3.0 / 7 * ln(3.0 / 7) + 4.0 / 7 * ln(4.0 / 7)) / ln(2.0)
        near(binary.entropy, 1.0, "Энтропия двоичного примера")
        near(binary.differenceEntropy, expectedDifferenceEntropy, "Энтропия разностей двоичного примера")
        near(binary.repetition?.penalty, 0.0, "Совпадения не превышают фон 1/2")
        near(binary.score, 100 * expectedDifferenceEntropy, "Ненулевое значение составного критерия")
        near(randomnessScore(0.9, 0.8, 0.3), 70.0, "Штраф повторов ограничивает оценку")

        check(analyzeSequence(intArrayOf(5), 0..9).score == null)
        check(analyzeSequence(intArrayOf(1, 9), 0..9).score == null)
        checked += 2
        rejects("пустая последовательность") { analyzeSequence(intArrayOf(), 0..9) }
        rejects("число вне диапазона") { analyzeSequence(intArrayOf(10), 0..9) }
        rejects("неверный сдвиг") { repetitionPenalty(intArrayOf(1, 2), 10, 0) }
        rejects("недопустимая разрядность") { numberRange(4) }

        val file = Files.createTempFile("lab01-table-check-", ".txt").toFile()
        try {
            file.writeText("01 02 34\n56 78 90\n")
            val table = DigitTable(file)
            check(generateTabularSequence(4, 2, table).contentEquals(intArrayOf(34, 56, 78, 90)))
            check(table.position == 12)
            checked += 2
            rejects("исчерпание таблицы без зацикливания") { table.nextNumber(1) }
            check(DigitTable(file, offset = 4).nextNumber(3) == 345)
            checked++
            rejects("отрицательное смещение") { DigitTable(file, -1) }
            file.writeText("123x456")
            rejects("посторонние символы в таблице") { DigitTable(file) }
            file.writeText(" \n")
            rejects("пустая таблица") { DigitTable(file) }
        } finally {
            file.delete()
        }

        val expectedJavaDigits = intArrayOf(0, 3, 8, 4, 0, 5, 5, 8, 9, 3)
        check(generateAlgorithmicSequence(10, 1, Random(42)).contentEquals(expectedJavaDigits))
        checked++
        for (digits in 1..3) {
            val first = generateAlgorithmicSequence(10_000, digits, Random(42))
            val second = generateAlgorithmicSequence(10_000, digits, Random(42))
            check(first.contentEquals(second))
            check(first.all { it in numberRange(digits) })
            checked += 2
        }
        println("Успешно: $checked проверок.")
    }
}
