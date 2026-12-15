package main

import "testing"

func TestGreeting(t *testing.T) {
	if greet("Go") != "Hello, Go" {
		t.Fatal("unexpected greeting")
	}
}
