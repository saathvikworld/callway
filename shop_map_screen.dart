import 'package:flutter/material.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class ShopMapScreen extends StatefulWidget {
  const ShopMapScreen({super.key});

  @override
  State<ShopMapScreen> createState() => _ShopMapScreenState();
}

class _ShopMapScreenState extends State<ShopMapScreen> {
  final _nameCtrl = TextEditingController();
  final _addressCtrl = TextEditingController();
  LatLng _picked = const LatLng(12.9716, 77.6412);
  bool _timingsKnown = true;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final markers = {
      for (final s in state.shops)
        Marker(
          markerId: MarkerId(s.id),
          position: LatLng(s.latitude, s.longitude),
          infoWindow: InfoWindow(title: s.name, snippet: s.address),
        ),
      Marker(
        markerId: const MarkerId('picked'),
        position: _picked,
        icon: BitmapDescriptor.defaultMarkerWithHue(BitmapDescriptor.hueCyan),
      ),
    };

    return Scaffold(
      appBar: AppBar(title: const Text('Shop Selection Map')),
      body: Column(
        children: [
          SizedBox(
            height: 250,
            child: GoogleMap(
              initialCameraPosition: CameraPosition(target: _picked, zoom: 14),
              markers: markers,
              onTap: (pos) => setState(() => _picked = pos),
            ),
          ),
          Expanded(
            child: ListView(
              padding: const EdgeInsets.all(14),
              children: [
                Text('Tapped: ${_picked.latitude.toStringAsFixed(5)}, ${_picked.longitude.toStringAsFixed(5)}',
                    style: const TextStyle(color: AppTheme.cyanAccent)),
                const SizedBox(height: 8),
                TextField(controller: _nameCtrl, decoration: const InputDecoration(labelText: 'Shop Name')),
                const SizedBox(height: 8),
                TextField(controller: _addressCtrl, decoration: const InputDecoration(labelText: 'Shop Address')),
                SwitchListTile(
                  value: _timingsKnown,
                  onChanged: (v) => setState(() => _timingsKnown = v),
                  title: const Text('Opening & Closing Timings Known?'),
                ),
                ElevatedButton(
                  onPressed: () async {
                    await state.createShop(
                      name: _nameCtrl.text.trim(),
                      category: 'Grocery',
                      address: _addressCtrl.text.trim(),
                      lat: _picked.latitude,
                      lng: _picked.longitude,
                      timingsKnown: _timingsKnown,
                    );
                    _nameCtrl.clear();
                    _addressCtrl.clear();
                  },
                  child: const Text('Save Shop at Selected Pin'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
