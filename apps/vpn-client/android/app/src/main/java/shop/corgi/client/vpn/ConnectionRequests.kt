package shop.corgi.client.vpn

/**
 * Tickets live only in this process. A permission result, queued start, or native callback
 * can affect the tunnel only while it still owns the latest ticket. Zero means no request.
 */
internal class ConnectionRequests {
    private var sequence = System.nanoTime().ushr(1)
    private var current = 0L

    @Synchronized
    fun begin(): Long {
        current = ++sequence
        return current
    }

    @Synchronized
    fun hasCurrent(): Boolean = current != 0L

    @Synchronized
    fun isCurrent(ticket: Long): Boolean = ticket != 0L && current == ticket

    @Synchronized
    fun complete(ticket: Long): Boolean {
        if (!isCurrent(ticket)) return false
        current = 0L
        return true
    }

    @Synchronized
    fun cancel() {
        current = 0L
    }
}
