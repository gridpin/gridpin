// Opens assets/beograd.bin (make it with `gridpin slice serbia.bin --bbox 20.20,44.70,20.65,44.95 --out
// example/assets/beograd.bin`), answers one address and one point, and shows the time each took.
import 'package:flutter/material.dart';
import 'package:gridpin/gridpin.dart';

void main() => runApp(const MaterialApp(home: Demo()));

class Demo extends StatefulWidget {
  const Demo({super.key});
  @override
  State<Demo> createState() => _DemoState();
}

class _DemoState extends State<Demo> {
  String text = 'Opening…';

  @override
  void initState() {
    super.initState();
    _run();
  }

  Future<void> _run() async {
    final watch = Stopwatch()..start();
    final gp = await openAsset('assets/beograd.bin');
    final opened = watch.elapsedMicroseconds;
    watch.reset();
    final hit = gp.geocode('Knez Mihailova 5, Beograd');
    final asked = watch.elapsedMicroseconds;
    final near = gp.reverse(44.8154522, 20.4593897);
    gp.close();
    setState(() => text = 'open ${opened / 1000} ms\n'
        'Knez Mihailova 5, Beograd → $hit (${asked / 1000} ms)\n'
        '44.8154522, 20.4593897 → $near');
  }

  @override
  Widget build(BuildContext context) =>
      Scaffold(appBar: AppBar(title: const Text('GridPin offline')), body: Padding(padding: const EdgeInsets.all(16), child: Text(text, key: const Key('answer'))));
}
