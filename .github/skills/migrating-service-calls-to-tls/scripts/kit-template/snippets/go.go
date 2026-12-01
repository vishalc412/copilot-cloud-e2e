// Go: calling {{PRODUCER}} with your client certificate.
package main

import (
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"net/http"
	"os"
)

func main() {
	cert, err := tls.LoadX509KeyPair("/etc/tls/{{PRODUCER}}/client.crt", "/etc/tls/{{PRODUCER}}/client.key")
	if err != nil {
		panic(err)
	}
	caPEM, err := os.ReadFile("/etc/tls/{{PRODUCER}}/ca-bundle.pem")
	if err != nil {
		panic(err)
	}
	roots := x509.NewCertPool() // every CA of ca-bundle.pem, and nothing from the system pool
	if !roots.AppendCertsFromPEM(caPEM) {
		panic("no CA certificate in ca-bundle.pem")
	}
	// client.crt holds your certificate, then its intermediate: every certificate of it is sent.
	transport := http.DefaultTransport.(*http.Transport).Clone() // keeps the default timeouts and HTTP/2
	transport.TLSClientConfig = &tls.Config{
		Certificates: []tls.Certificate{cert},
		RootCAs:      roots,
		MinVersion:   tls.VersionTLS12,
		// Never set the skip-verification option.
	}
	client := &http.Client{Transport: transport}
	resp, err := client.Get("{{ENDPOINT}}")
	if err != nil {
		panic(err)
	}
	defer resp.Body.Close()
	fmt.Println(resp.StatusCode)
}
