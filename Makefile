.PHONY: build serve

build:
	uv run --locked build-blog

serve:
	uv run --locked serve-blog
