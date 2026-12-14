from pyscript import when, display, web


@when("click", "#my-button")
def handler(event):
    display("Button clicked!", target="output", append=False)
    label_text = web.page["label"].value
    display(label_text, target="output")
