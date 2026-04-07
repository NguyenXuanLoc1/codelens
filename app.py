from flask import Flask, render_template, request, jsonify
import os, ast, math, tempfile, zipfile
from radon.raw import analyze
from radon.complexity import cc_visit
from radon.metrics import h_visit, mi_visit

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

def grade(value, thresholds, reverse=False):
    grades = ['A','B','C','D','F']
    for i, t in enumerate(thresholds):
        if (value <= t if not reverse else value >= t):
            return grades[i]
    return grades[-1]

def analyze_code(filename, source):
    result = {"file": filename, "error": None}
    try:
        raw = analyze(source)
        result["loc"] = raw.loc
        result["lloc"] = raw.lloc
        result["cloc"] = raw.comments
        result["blank"] = raw.blank
        result["comment_density"] = round((raw.comments / raw.loc * 100) if raw.loc else 0, 1)

        cc_results = cc_visit(source)
        if cc_results:
            complexities = [b.complexity for b in cc_results]
            result["avg_cc"] = round(sum(complexities) / len(complexities), 1)
            result["max_cc"] = max(complexities)
            result["cc_grade"] = grade(result["avg_cc"], [5, 10, 15, 20])
        else:
            result["avg_cc"] = 0
            result["max_cc"] = 0
            result["cc_grade"] = "A"

        h = h_visit(source)
        if h and hasattr(h, 'total'):
            ht = h.total
            result["hv"] = round(ht.volume, 1)
            result["hd"] = round(ht.difficulty, 2)
            result["he"] = round(ht.effort, 0)
        else:
            result["hv"] = result["hd"] = result["he"] = 0

        mi = mi_visit(source, multi=True)
        result["mi"] = round(mi, 1)
        result["mi_grade"] = grade(mi, [20, 40, 60, 80], reverse=True)

        # AI suggestions via AST
        suggestions = []
        try:
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    lines = (node.end_lineno - node.lineno + 1) if hasattr(node, 'end_lineno') else 0
                    if lines > 50:
                        suggestions.append({
                            "func": node.name,
                            "issue": f"Long Method ({lines} lines)",
                            "suggestion": "Extract Method → split into smaller focused functions"
                        })
                    # Check nesting
                    max_depth = [0]
                    def check_depth(n, depth=0):
                        if isinstance(n, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
                            max_depth[0] = max(max_depth[0], depth + 1)
                            for child in ast.iter_child_nodes(n):
                                check_depth(child, depth + 1)
                        else:
                            for child in ast.iter_child_nodes(n):
                                check_depth(child, depth)
                    check_depth(node)
                    if max_depth[0] > 3:
                        suggestions.append({
                            "func": node.name,
                            "issue": f"Deep Nesting ({max_depth[0]} levels)",
                            "suggestion": "Reduce nesting with early-return guard clauses"
                        })
        except:
            pass
        result["suggestions"] = suggestions

    except Exception as e:
        result["error"] = str(e)
    return result

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_files():
    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({"error": "No files uploaded"}), 400

    results = []
    for f in files:
        if f.filename.endswith('.py'):
            source = f.read().decode('utf-8', errors='ignore')
            results.append(analyze_code(f.filename, source))

    if not results:
        return jsonify({"error": "No .py files found"}), 400

    # Aggregate
    total_loc = sum(r.get("loc", 0) for r in results)
    total_lloc = sum(r.get("lloc", 0) for r in results)
    total_cloc = sum(r.get("cloc", 0) for r in results)
    total_blank = sum(r.get("blank", 0) for r in results)
    avg_cc = round(sum(r.get("avg_cc", 0) for r in results) / len(results), 1)
    max_cc = max((r.get("max_cc", 0) for r in results), default=0)
    avg_mi = round(sum(r.get("mi", 0) for r in results) / len(results), 1)
    comment_density = round((total_cloc / total_loc * 100) if total_loc else 0, 1)
    cc_grade = grade(avg_cc, [5, 10, 15, 20])
    mi_grade = grade(avg_mi, [20, 40, 60, 80], reverse=True)

    all_suggestions = []
    for r in results:
        for s in r.get("suggestions", []):
            all_suggestions.append({"file": r["file"], **s})

    return jsonify({
        "summary": {
            "files": len(results),
            "loc": total_loc,
            "lloc": total_lloc,
            "cloc": total_cloc,
            "blank": total_blank,
            "comment_density": comment_density,
            "avg_cc": avg_cc,
            "max_cc": max_cc,
            "cc_grade": cc_grade,
            "avg_mi": avg_mi,
            "mi_grade": mi_grade,
        },
        "files": results,
        "suggestions": all_suggestions
    })

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
