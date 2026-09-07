// =====================================================================
//  LAB 2 + 3 : AES-256-GCM PAYLOAD ENCRYPTION AND HMAC-SHA-256 INTEGRITY
//  Project Task 2 - "Apply AES-256 for encrypting messages and files"
//                   "Use HMAC for message integrity and authentication"
//
//  This deliberately uses the SAME JCA API that Conversations uses on
//  Android (javax.crypto, "AES/GCM/NoPadding"), so the lab result is
//  directly comparable to the shipped implementation in
//  crypto/axolotl/XmppAxolotlMessage.java and http/HttpUploadConnection.java
//
//  Run with the single-file source launcher (JDK 11+):
//      java CryptoLab.java
// =====================================================================
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.Mac;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.Arrays;
import java.util.HexFormat;

public class CryptoLab {

    static final SecureRandom RNG = new SecureRandom();
    static final HexFormat HEX = HexFormat.of();

    static void banner(String s) {
        System.out.println();
        System.out.println("=".repeat(70));
        System.out.println("  " + s);
        System.out.println("=".repeat(70));
    }

    static void kv(String k, Object v) {
        System.out.printf("  %-26s %s%n", k + ":", v);
    }

    public static void main(String[] args) throws Exception {
        System.out.println("#####################################################################");
        System.out.println("#  CRYPTO LAB - AES-GCM + HMAC-SHA256");
        System.out.println("#  JVM      : " + System.getProperty("java.version"));
        System.out.println("#  Provider : " + Cipher.getInstance("AES/GCM/NoPadding").getProvider().getName());
        System.out.println("#####################################################################");

        demoMessageEncryption();
        demoKeySizeComparison();
        demoFileEncryption();
        demoTamperDetection();
        demoHmac();
        demoEncryptThenMac();

        System.out.println("\n################  CRYPTO LAB COMPLETE  ################");
    }

    // -----------------------------------------------------------------
    //  [1] AES-256-GCM message encryption
    // -----------------------------------------------------------------
    static void demoMessageEncryption() throws Exception {
        banner("[1] AES-256-GCM MESSAGE ENCRYPTION");

        String plaintext = "Meet me at the safe house at 21:00. Do not bring your phone.";

        KeyGenerator kg = KeyGenerator.getInstance("AES");
        kg.init(256);                                  // AES-256 as required by the brief
        SecretKey key = kg.generateKey();

        byte[] iv = new byte[12];                      // 96-bit IV is the GCM standard
        RNG.nextBytes(iv);

        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(128, iv));
        byte[] ct = c.doFinal(plaintext.getBytes(StandardCharsets.UTF_8));

        // In GCM the trailing 16 bytes are the authentication tag
        byte[] body = Arrays.copyOfRange(ct, 0, ct.length - 16);
        byte[] tag  = Arrays.copyOfRange(ct, ct.length - 16, ct.length);

        kv("Plaintext", "\"" + plaintext + "\"");
        kv("Plaintext length", plaintext.length() + " bytes");
        kv("Algorithm", "AES/GCM/NoPadding");
        kv("Key size", (key.getEncoded().length * 8) + " bit");
        kv("Key (hex)", HEX.formatHex(key.getEncoded()));
        kv("IV (hex)", HEX.formatHex(iv));
        kv("Ciphertext (hex)", HEX.formatHex(body));
        kv("Auth tag (hex)", HEX.formatHex(tag) + "  <- 128-bit GCM tag");

        // decrypt
        Cipher d = Cipher.getInstance("AES/GCM/NoPadding");
        d.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, iv));
        String back = new String(d.doFinal(ct), StandardCharsets.UTF_8);
        kv("Decrypted", "\"" + back + "\"");
        kv("Round-trip match", back.equals(plaintext) ? "PASS" : "FAIL");
    }

    // -----------------------------------------------------------------
    //  [2] What the shipped app actually uses vs what the brief asks for
    // -----------------------------------------------------------------
    static void demoKeySizeComparison() throws Exception {
        banner("[2] AES-128 vs AES-256 - SHIPPED APP vs PROJECT REQUIREMENT");

        String msg = "same plaintext, two key sizes";
        for (int bits : new int[]{128, 256}) {
            KeyGenerator kg = KeyGenerator.getInstance("AES");
            kg.init(bits);
            SecretKey k = kg.generateKey();
            byte[] iv = new byte[12];
            RNG.nextBytes(iv);
            Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.ENCRYPT_MODE, k, new GCMParameterSpec(128, iv));
            byte[] ct = c.doFinal(msg.getBytes(StandardCharsets.UTF_8));
            System.out.printf("  AES-%-3d  key=%2d bytes  ct+tag=%3d bytes  %s%n",
                    bits, k.getEncoded().length, ct.length,
                    bits == 128 ? "<- OMEMO message payload (XmppAxolotlMessage.java:114)"
                                : "<- file transfer (HttpUploadConnection.java:129)");
        }
        System.out.println();
        System.out.println("  NOTE: XEP-0384 (OMEMO v0.3) MANDATES a 128-bit payload key, so the");
        System.out.println("        message path is 128-bit by protocol, not by oversight. The file");
        System.out.println("        transfer path already uses a 256-bit key (44-byte key||IV blob).");
    }

    // -----------------------------------------------------------------
    //  [3] AES-256-GCM file encryption == Conversations' aesgcm:// scheme
    // -----------------------------------------------------------------
    static void demoFileEncryption() throws Exception {
        banner("[3] AES-256-GCM FILE ENCRYPTION (aesgcm:// scheme)");

        Path dir = Path.of("D:\\SecureMessagingProject\\labs\\files");
        Files.createDirectories(dir);
        Path plain = dir.resolve("secret-document.txt");
        Files.writeString(plain, """
                CONFIDENTIAL - PROJECT HANDOVER NOTES
                Account: alice@secure.lab
                Server : xmpp.secure.lab
                This file is transferred over an XMPP HTTP File Upload slot.
                The server only ever sees the ciphertext below.
                """);

        // Conversations generates a single 44-byte blob = 12-byte IV || 32-byte key
        byte[] keyIv = new byte[44];
        RNG.nextBytes(keyIv);
        byte[] iv  = Arrays.copyOfRange(keyIv, 0, 12);
        byte[] key = Arrays.copyOfRange(keyIv, 12, 44);

        byte[] data = Files.readAllBytes(plain);
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, iv));
        byte[] enc = c.doFinal(data);

        Path encPath = dir.resolve("secret-document.txt.aesgcm");
        Files.write(encPath, enc);

        kv("Plaintext file", plain.getFileName() + "  (" + data.length + " bytes)");
        kv("Ciphertext file", encPath.getFileName() + "  (" + enc.length + " bytes, +16 GCM tag)");
        kv("Key size", (key.length * 8) + " bit  (AES-256)");
        kv("IV || KEY blob", HEX.formatHex(keyIv) + "  (44 bytes)");

        // The key never touches the server: it rides in the URL *fragment*
        String url = "aesgcm://upload.secure.lab/9f2c/secret-document.txt#" + HEX.formatHex(keyIv);
        System.out.println();
        System.out.println("  URL handed to the recipient (inside the OMEMO-encrypted message):");
        System.out.println("    " + url);
        System.out.println();
        System.out.println("  The part after '#' is a URI FRAGMENT - browsers and HTTP clients never");
        System.out.println("  transmit it, so the upload server stores only opaque ciphertext.");

        System.out.println();
        System.out.println("  First 160 bytes of what the server actually stores:");
        byte[] head = Arrays.copyOfRange(enc, 0, Math.min(160, enc.length));
        System.out.println(hexDump(head));

        // prove the recipient can recover it
        Cipher d = Cipher.getInstance("AES/GCM/NoPadding");
        d.init(Cipher.DECRYPT_MODE, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, iv));
        byte[] dec = d.doFinal(enc);
        Files.write(dir.resolve("secret-document.decrypted.txt"), dec);
        kv("Recipient decrypt", Arrays.equals(dec, data) ? "PASS - byte-identical to original" : "FAIL");
    }

    // -----------------------------------------------------------------
    //  [4] GCM tamper detection
    // -----------------------------------------------------------------
    static void demoTamperDetection() throws Exception {
        banner("[4] TAMPER DETECTION - A FLIPPED BIT MUST BREAK DECRYPTION");

        KeyGenerator kg = KeyGenerator.getInstance("AES");
        kg.init(256);
        SecretKey key = kg.generateKey();
        byte[] iv = new byte[12];
        RNG.nextBytes(iv);

        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        c.init(Cipher.ENCRYPT_MODE, key, new GCMParameterSpec(128, iv));
        byte[] ct = c.doFinal("Transfer 500 to account 12345".getBytes(StandardCharsets.UTF_8));

        kv("Original ciphertext", HEX.formatHex(ct));

        // A malicious server flips ONE bit in the ciphertext
        byte[] tampered = ct.clone();
        tampered[5] ^= 0x01;
        kv("Tampered ciphertext", HEX.formatHex(tampered));
        kv("Bits changed", "1  (byte index 5, LSB)");

        System.out.println();
        try {
            Cipher d = Cipher.getInstance("AES/GCM/NoPadding");
            d.init(Cipher.DECRYPT_MODE, key, new GCMParameterSpec(128, iv));
            d.doFinal(tampered);
            System.out.println("  RESULT: *** SECURITY FAILURE - tampering was NOT detected ***");
        } catch (javax.crypto.AEADBadTagException e) {
            System.out.println("  RESULT: AEADBadTagException - \"" + e.getMessage() + "\"");
            System.out.println("  -> The modified message is REJECTED, not shown to the user. PASS");
        }
    }

    // -----------------------------------------------------------------
    //  [5] HMAC-SHA-256 integrity and authentication
    // -----------------------------------------------------------------
    static void demoHmac() throws Exception {
        banner("[5] HMAC-SHA-256 MESSAGE INTEGRITY AND AUTHENTICATION");

        byte[] macKey = new byte[32];
        RNG.nextBytes(macKey);
        String message = "alice@secure.lab -> bob@secure.lab : session established";

        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(macKey, "HmacSHA256"));
        byte[] tag = mac.doFinal(message.getBytes(StandardCharsets.UTF_8));

        kv("Message", "\"" + message + "\"");
        kv("MAC key size", (macKey.length * 8) + " bit");
        kv("HMAC-SHA256", HEX.formatHex(tag));

        // Receiver recomputes over an ALTERED message
        String altered = message.replace("session established", "session hijacked  ");
        mac.reset();
        byte[] tag2 = mac.doFinal(altered.getBytes(StandardCharsets.UTF_8));

        System.out.println();
        kv("Altered message", "\"" + altered + "\"");
        kv("Recomputed HMAC", HEX.formatHex(tag2));
        // Constant-time comparison - never use Arrays.equals on secrets
        boolean ok = MessageDigest.isEqual(tag, tag2);
        kv("MessageDigest.isEqual", ok + "  -> integrity check " + (ok ? "PASSED" : "FAILED, message discarded"));
        System.out.println();
        System.out.println("  Note: MessageDigest.isEqual() is used rather than Arrays.equals()");
        System.out.println("  because it compares in constant time and does not leak, through");
        System.out.println("  timing, how many leading bytes of a forged tag were correct.");
    }

    // -----------------------------------------------------------------
    //  [6] Encrypt-then-MAC composition (the OMEMO:2 / SCE construction)
    // -----------------------------------------------------------------
    static void demoEncryptThenMac() throws Exception {
        banner("[6] ENCRYPT-THEN-MAC (AES-256-CBC + HMAC-SHA-256)");

        System.out.println("  OMEMO:2 (XEP-0384 v0.8) replaces AES-GCM with AES-256-CBC plus an");
        System.out.println("  explicit HMAC-SHA-256, because GCM tags are malleable when the same");
        System.out.println("  key is reused across devices. Construction shown below.");
        System.out.println();

        byte[] master = new byte[64];
        RNG.nextBytes(master);
        byte[] encKey = Arrays.copyOfRange(master, 0, 32);   // AES-256 key
        byte[] macKey = Arrays.copyOfRange(master, 32, 64);  // HMAC key - MUST be separate

        byte[] iv = new byte[16];
        RNG.nextBytes(iv);
        Cipher c = Cipher.getInstance("AES/CBC/PKCS5Padding");
        c.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(encKey, "AES"),
                new javax.crypto.spec.IvParameterSpec(iv));
        byte[] ct = c.doFinal("OMEMO:2 stanza content element".getBytes(StandardCharsets.UTF_8));

        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(macKey, "HmacSHA256"));
        mac.update(iv);          // the IV is authenticated too
        byte[] tag = mac.doFinal(ct);

        kv("Encryption key", HEX.formatHex(encKey) + "  (AES-256)");
        kv("MAC key", HEX.formatHex(macKey) + "  (separate!)");
        kv("IV", HEX.formatHex(iv));
        kv("Ciphertext", HEX.formatHex(ct));
        kv("HMAC(IV || CT)", HEX.formatHex(tag));
        System.out.println();
        System.out.println("  Verification order on receive: check the HMAC FIRST, and only");
        System.out.println("  decrypt if it validates. Decrypting first exposes a padding oracle.");
    }

    // -----------------------------------------------------------------
    static String hexDump(byte[] data) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < data.length; i += 16) {
            sb.append(String.format("    %04x  ", i));
            StringBuilder ascii = new StringBuilder();
            for (int j = 0; j < 16; j++) {
                if (i + j < data.length) {
                    sb.append(String.format("%02x ", data[i + j]));
                    char ch = (char) (data[i + j] & 0xFF);
                    ascii.append(ch >= 32 && ch < 127 ? ch : '.');
                } else {
                    sb.append("   ");
                    ascii.append(' ');
                }
            }
            sb.append(" |").append(ascii).append("|\n");
        }
        return sb.toString();
    }
}
