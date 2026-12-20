package shop.corgi.client.core

import java.time.ZonedDateTime
import java.util.TimeZone
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test

/** v1.7.3 (N12, phase 2): traffic by day (VPN and direct) and the speed test's arithmetic. */
class TrafficHistoryTest {
    private val utc = TimeZone.getTimeZone("UTC")

    @Test fun addsUpWithinADay() {
        var json = "{}"
        json = TrafficHistory.add(json, "2026-11-08", 1000, 10)
        json = TrafficHistory.add(json, "2026-11-08", 500, 5)
        json = TrafficHistory.add(json, "2026-11-07", 7, 0)
        assertEquals(
            listOf(TrafficHistory.Day("2026-11-07", 7, 0), TrafficHistory.Day("2026-11-08", 1500, 15)),
            TrafficHistory.read(json)
        )
    }

    @Test fun keepsNinetyDaysAndIgnoresJunk() {
        var json = "{\"bad\": [1, 2], \"2026-01-01\": \"x\"}"
        val start = 1_767_225_600_000L // 2026-01-01 UTC
        for (i in 0 until 100) json = TrafficHistory.add(json, TrafficHistory.day(start + i * 86_400_000L, utc), 1, 1)
        val days = TrafficHistory.read(json)
        assertEquals(TrafficHistory.KEEP_DAYS, days.size)
        assertEquals("2026-01-11", days.first().day)
        assertTrue(TrafficHistory.read("not json").isEmpty())
        assertThrows(IllegalArgumentException::class.java) { TrafficHistory.add("{}", "yesterday", 1, 1) }
    }

    @Test fun negativeCountersAreNotAdded() {
        val json = TrafficHistory.add("{}", "2026-11-08", -5, -1)
        assertEquals(TrafficHistory.Day("2026-11-08", 0, 0), TrafficHistory.read(json).single())
    }

    @Test fun theSeriesHasEveryDayInOrder() {
        val today = System.currentTimeMillis()
        val json = TrafficHistory.add("{}", TrafficHistory.day(today), 42, 4)
        val week = TrafficHistory.series(json, 7, today)
        assertEquals(7, week.size)
        assertEquals(42L, week.last().vpn)
        assertTrue(week.dropLast(1).all { it.vpn == 0L && it.direct == 0L })
        assertEquals(week.map { it.day }.sorted(), week.map { it.day })
    }

    @Test fun springClockChangeKeepsTrafficOnItsCalendarDay() {
        val json = TrafficHistory.add("{}", "2026-03-29", 420, 42)
        val week = berlinSeries(json, 7, "2026-03-30T00:15:00+02:00[Europe/Berlin]")

        assertEquals(
            listOf("2026-03-24", "2026-03-25", "2026-03-26", "2026-03-27", "2026-03-28", "2026-03-29", "2026-03-30"),
            week.map { it.day },
        )
        assertEquals(TrafficHistory.Day("2026-03-29", 420, 42), week[5])
        assertEquals(420L, week.sumOf { it.vpn })
        assertEquals(42L, week.sumOf { it.direct })
    }

    @Test fun autumnClockChangeCountsTheSameDayOnlyOnce() {
        val json = TrafficHistory.add("{}", "2026-10-25", 700, 70)
        val month = berlinSeries(json, 30, "2026-10-25T23:30:00+01:00[Europe/Berlin]")

        assertEquals(30, month.map { it.day }.distinct().size)
        assertEquals("2026-09-26", month.first().day)
        assertEquals(TrafficHistory.Day("2026-10-25", 700, 70), month.last())
        assertEquals(700L, month.sumOf { it.vpn })
        assertEquals(70L, month.sumOf { it.direct })
    }

    private fun berlinSeries(json: String, days: Int, date: String): List<TrafficHistory.Day> {
        val now = ZonedDateTime.parse(date)
        return TrafficHistory.series(json, days, now.toInstant().toEpochMilli(), TimeZone.getTimeZone(now.zone))
    }

    @Test fun megabitsPerSecond() {
        assertEquals(80.0, SpeedTest.mbps(10_000_000, 1000), 0.001)
        assertEquals(0.0, SpeedTest.mbps(10, 0), 0.0)
    }
}
