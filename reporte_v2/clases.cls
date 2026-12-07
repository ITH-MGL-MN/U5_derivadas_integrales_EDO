\RequirePackage{fix-cm}   % tamaños de letra de Computer Modern sin huecos
\LoadClass[11pt,a4paper]{article}% --- Paquetes de Idioma y Tipografía ---
\usepackage[utf8]{inputenc}
\usepackage[spanish,es-tabla]{babel}
\usepackage{amsmath, amssymb}
\usepackage{graphicx}
\usepackage{xcolor}

% --- Tablas Avanzadas (Estilo clases.tex / pixhawk_2_4_8.tex) ---
\usepackage{tabularray}
\UseTblrLibrary{booktabs}
\usepackage{booktabs}

% Estilo único de las tablas: una línea por fila, encabezado en negritas y
% bordes exterior y de encabezado más gruesos. Se usa en cada tabla con
% \begin{tblr}[theme=mn]{colspec={...}}.
\NewTblrTheme{mn}{
	\SetTblrInner{
			cells = {valign=m},
			row{1} = {font=\bfseries},
			hlines = {0.3pt},
			hline{1,Z} = {0.9pt},
			hline{2} = {0.6pt},
			vlines = {0.3pt},
			rowsep = {2.5pt},
		}
}
\usepackage{caption}
\usepackage{subcaption}

% --- Geometría e Hipervínculos ---
\usepackage[top=2.5cm, bottom=2.5cm, left=2cm, right=2cm]{geometry}
\usepackage{hyperref}

% --- Figuras vectoriales dibujadas dentro del documento ---
\usepackage{tikz}
\usetikzlibrary{babel,arrows.meta,calc,positioning,shapes.geometric}

\definecolor{colorreferences}{RGB}{48,134,3}
\definecolor{mintedbackground}{rgb}{0.95,0.95,0.95}

\hypersetup{
    colorlinks=true,
    linkcolor=red,
    citecolor=colorreferences,
    urlcolor=blue
}

% --- Colores de los esquemas dibujados con TikZ ---
\definecolor{azulMN}{RGB}{31,78,121}
\definecolor{moradoMN}{RGB}{52,73,94}
\definecolor{grisMN}{RGB}{77,77,77}
\definecolor{rojoMN}{RGB}{192,57,43}
\definecolor{verdeMN}{RGB}{46,125,50}
\definecolor{amarilloMN}{RGB}{255,204,51}
\definecolor{laranjaMN}{RGB}{230,126,34}

\graphicspath{{img/}{portada/}}  % Las imágenes se buscarán en la carpeta "img"