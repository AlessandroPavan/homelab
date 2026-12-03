.PHONY: build diff

build:
	@kubectl kustomize . > /dev/null && echo "Kustomize build OK"

diff:
	@kubectl diff -k .
