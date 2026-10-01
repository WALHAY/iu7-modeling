import java.io.File
import java.util.Random

fun numberRange(digits: Int): IntRange = when (digits) {
    1 -> 0..9
    2 -> 10..99
    3 -> 100..999
    else -> throw IllegalArgumentException("Число разрядов должно быть от 1 до 3.")
}

// Просто читаем цифры из готового файла.
class DigitTable(file: File, offset: Int = 0) {
    private val digits: String
    var position: Int = offset
        private set

    init {
        require(file.isFile) { "Не найдена таблица: ${file.path}" }
        val contents = file.readText(Charsets.UTF_8)
        require(contents.all { it in '0'..'9' || it.isWhitespace() }) {
            "В таблице допустимы только цифры ASCII и пробельные символы."
        }
        digits = contents.filter { it in '0'..'9' }
        require(digits.isNotEmpty()) { "Таблица цифр пуста." }
        require(offset in 0 until digits.length) { "Смещение должно быть от 0 до ${digits.length - 1}." }
    }

    fun nextNumber(width: Int): Int {
        val range = numberRange(width)
        while (true) {
            require(position <= digits.length - width) {
                "Таблица закончилась на позиции $position. Уменьшите объём или укажите больший файл."
            }
            var number = 0
            repeat(width) { number = number * 10 + (digits[position++] - '0') }
            // Например, 03 не считаем двухразрядным числом.
            if (number in range) return number
        }
    }
}

fun generateTabularSequence(count: Int, digits: Int, table: DigitTable): IntArray {
    require(count > 0) { "Количество чисел должно быть положительным." }
    numberRange(digits)
    return IntArray(count) { table.nextNumber(digits) }
}

// Стандартный генератор Java.
fun generateAlgorithmicSequence(count: Int, digits: Int, random: Random): IntArray {
    require(count > 0) { "Количество чисел должно быть положительным." }
    val range = numberRange(digits)
    return IntArray(count) { range.first + random.nextInt(range.last - range.first + 1) }
}
