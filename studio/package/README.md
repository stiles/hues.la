# los-angeles.css

75 Los Angeles colors, grouped into Daytime, Golden Hour and After Dark.

For a plain HTML project, put `los-angeles.css` beside your HTML file and include it before your own styles.

```html
<link rel="stylesheet" href="los-angeles.css">
```

For a project with a bundler, install the local preview using `npm install ./los-angeles-css-0.1.0.tgz` and load the stylesheet in your entry file.

```js
import "los-angeles-css/los-angeles.css";
```

Use the printed names directly in CSS.

```css
body {
  background: var({{June Gloom}});
  color: var({{Echo Park Lake}});
}

a {
  color: var({{Dodger Stadium}});
}
```

The stylesheet defines all 75 properties on `:root`. Check for existing names such as `{{Golden Hour}}` in your project. The file `los-angeles-css/colors.json` contains the display name, variable, hex and group for each color in poster order.

This is a private, local preview. The package name is provisional.
