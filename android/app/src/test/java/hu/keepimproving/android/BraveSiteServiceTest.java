package hu.keepimproving.android;

import org.junit.Test;
import static org.junit.Assert.assertEquals;

public class BraveSiteServiceTest {
    @Test public void visibleAddressUsesOnlyItsOwnAuthority() {
        assertEquals("example.com",BraveSiteService.host("example.com/?next=https://other.org/page"));
        assertEquals("example.com",BraveSiteService.host("https://example.com/a readable page"));
        assertEquals("example.com",BraveSiteService.host("example.com/#https://example.org"));
        assertEquals("example.com",BraveSiteService.host("example.com/?q="+"a".repeat(3000)));
        assertEquals("",BraveSiteService.host("about:blank?next=https://example.com"));
        assertEquals("",BraveSiteService.host("search words/https://example.com"));
    }
    @Test public void extractsOnlyCanonicalDomainFromVisibleAddress() {
        assertEquals("www.example.com",BraveSiteService.host("https://WWW.Example.com/watch?v=secret#text"));
        assertEquals("m.example.com",BraveSiteService.host("m.example.com/news"));
        assertEquals("xn--bcher-kva.example",BraveSiteService.host("https://bücher.example/"));
        assertEquals("example.com",BraveSiteService.host("http://example.com.:8080"));
    }
    @Test public void ignoresNonWebAddressesAndUntrustedText() {
        for(String value:new String[]{"", "example search", "brave://newtab/", "chrome://settings",
            "file:///example.com", "https://example.com@evil.com/", "https://example.com%40evil.com/",
            "https://example.com\\evil.com", "https://example.com:65536/", "bad..example.com",
            "https://192.168.0.1", "https://tracker.local/"})
            assertEquals(value,"",BraveSiteService.host(value));
        assertEquals("",BraveSiteService.host(null));
    }
    @Test public void canonicalizesLoopbackWithoutPathOrQuery() {
        assertEquals("127.0.0.1:8080",BraveSiteService.host("http://localhost:8080/private"));
        assertEquals("127.0.0.1:8080",BraveSiteService.host("http://[::1]:8080/private"));
        assertEquals("127.0.0.1:443",BraveSiteService.host("https://127.0.0.1"));
    }
}
