package table

import java.io.File
import java.security.SecureRandom

/** Однократная подготовка таблицы. Для обычного запуска лабораторной не требуется. */
fun main(args: Array<String>) {
    require(args.size in 1..2) { "CreateDigitTableKt FILE [COUNT=100000]" }
    val file = File(args[0])
    require(!file.exists()) { "Файл уже существует; выберите другое имя, чтобы сохранить результаты опыта." }
    val count = if (args.size == 2) {
        args[1].toIntOrNull() ?: throw IllegalArgumentException("Некорректное количество цифр.")
    } else 100_000
    require(count > 0) { "Количество цифр должно быть положительным." }
    val random = SecureRandom()
    file.parentFile?.mkdirs()
    file.bufferedWriter(Charsets.UTF_8).use { writer ->
        repeat(count) { i ->
            writer.write('0'.code + random.nextInt(10))
            if ((i + 1) % 100 == 0 || i == count - 1) writer.newLine()
        }
    }
    println("Записано $count цифр в ${file.path}; источник: SecureRandom/${random.algorithm}.")
}
