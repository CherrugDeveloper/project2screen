UUID := project2screen@CherrugDeveloper.github.io

.PHONY: pack lint install enable disable clean

# Pack output to build/ (not in git)
pack:
	mkdir -p build
	cd $(UUID) && zip -r ../build/$(UUID).shell-extension.zip .

lint:
	npm run lint

install: pack
	gnome-extensions install --force build/$(UUID).shell-extension.zip

enable:
	gnome-extensions enable $(UUID)

disable:
	gnome-extensions disable $(UUID)

clean:
	rm -rf build