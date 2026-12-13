UUID := project2screen@CherrugDeveloper.github.io

.PHONY: pack lint install clean

# 打包輸出到 build/（不進 git）。
pack:
	gnome-extensions pack --force --out-dir=build $(UUID)

lint:
	npm run lint

install: pack
	gnome-extensions install --force build/$(UUID).shell-extension.zip

clean:
	rm -rf build
