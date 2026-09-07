// =====================================================================
//  LAB 9 : FRIDA DYNAMIC INSTRUMENTATION OF CONVERSATIONS
//
//  Hooks the JCA crypto primitives the OMEMO path uses, so the AES
//  session keys and the AES-GCM / HMAC setup can be observed in the
//  LIVE process as a message is encrypted. This is the exposure the
//  static findings imply but do not demonstrate: key material sitting
//  unprotected in the app's own address space, readable by code running
//  inside it.
//
//  Run through the Frida 17 CLI (which bundles the Java bridge):
//    frida -U -p <pid> -l frida_omemo_hook.js -o lab9.log
//
//  Only constructors and init() methods are wrapped - never a hot method
//  like Cipher.doFinal() - so instrumenting the running app is stable.
// =====================================================================

function b2h(arr) {
    var s = '';
    for (var i = 0; i < arr.length; i++) {
        s += ('0' + (arr[i] & 0xff).toString(16)).slice(-2);
    }
    return s;
}

function ts() {
    var d = new Date();
    return ('0' + d.getHours()).slice(-2) + ':' +
           ('0' + d.getMinutes()).slice(-2) + ':' +
           ('0' + d.getSeconds()).slice(-2) + '.' +
           ('00' + d.getMilliseconds()).slice(-3);
}

Java.perform(function () {
    console.log('############################################################');
    console.log('# LAB 9 : FRIDA - LIVE OMEMO KEY MATERIAL   frida ' + Frida.version);
    console.log('# target: eu.siacs.conversations   (JCA hooks, init-only)');
    console.log('############################################################');

    // ---- 1. SecretKeySpec: the raw symmetric key, as it is built ----
    var SecretKeySpec = Java.use('javax.crypto.spec.SecretKeySpec');
    SecretKeySpec.$init.overload('[B', 'java.lang.String').implementation = function (key, algo) {
        if (algo.indexOf('AES') >= 0 || algo.indexOf('Hmac') >= 0) {
            var bits = key.length * 8;
            var role = '';
            if (algo.indexOf('AES') >= 0 && bits === 128) role = '  <- OMEMO message payload key';
            else if (algo.indexOf('AES') >= 0 && bits === 256) role = '  <- 256-bit key (file transfer size)';
            else if (algo.indexOf('Hmac') >= 0) role = '  <- HMAC key';
            console.log(ts() + ' [KEY]    ' + algo + '  ' + bits + '-bit' + role);
            console.log('                  ' + b2h(key));
        }
        return this.$init(key, algo);
    };

    // ---- 2. Cipher.init: an AES cipher armed with key + IV ----
    var Cipher = Java.use('javax.crypto.Cipher');
    var OP = { 1: 'ENCRYPT', 2: 'DECRYPT', 3: 'WRAP', 4: 'UNWRAP' };
    function ci(self, m) {
        var a = self.getAlgorithm();
        if (a && a.indexOf('AES') >= 0) {
            console.log(ts() + ' [CIPHER] ' + a + '  ' + (OP[m] || m));
        }
    }
    Cipher.init.overload('int', 'java.security.Key').implementation = function (m, k) {
        ci(this, m); return this.init(m, k);
    };
    Cipher.init.overload('int', 'java.security.Key', 'java.security.spec.AlgorithmParameterSpec').implementation = function (m, k, p) {
        ci(this, m); return this.init(m, k, p);
    };
    Cipher.init.overload('int', 'java.security.Key', 'java.security.AlgorithmParameters').implementation = function (m, k, p) {
        ci(this, m); return this.init(m, k, p);
    };

    // ---- 3. Mac.init: carries the HMAC key ----
    var Mac = Java.use('javax.crypto.Mac');
    Mac.init.overload('java.security.Key').implementation = function (k) {
        try {
            var a = this.getAlgorithm();
            if (a && a.indexOf('Hmac') >= 0) console.log(ts() + ' [MAC]    ' + a + ' armed with a key');
        } catch (e) {}
        return this.init(k);
    };

    // ---- 4. Conversations' own OMEMO message object (best-effort) ----
    try {
        var XAM = Java.use('eu.siacs.conversations.crypto.axolotl.XmppAxolotlMessage');
        XAM.encrypt.overloads.forEach(function (ov) {
            ov.implementation = function () {
                console.log(ts() + ' [OMEMO]  XmppAxolotlMessage.encrypt() - sealing a message');
                return ov.apply(this, arguments);
            };
        });
        console.log('.. hooked XmppAxolotlMessage.encrypt (' + XAM.encrypt.overloads.length + ' overload(s))');
    } catch (e) {
        console.log('.. XmppAxolotlMessage not hooked: ' + e.message);
    }

    console.log('.. hooks installed; waiting for crypto activity');
    console.log('');
});
