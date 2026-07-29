using UnityEngine;
using UnityEngine.UIElements;

namespace Game.UI
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(UIDocument))]
    public sealed class SafeAreaController : MonoBehaviour
    {
        [SerializeField] private string safeAreaElementName = "safe-area";
        [SerializeField] private PanelSettings panelSettingsAsset;
        [SerializeField] private VisualTreeAsset visualTreeAsset;

        private UIDocument document;
        private VisualElement root;
        private VisualElement safeAreaElement;
        private Rect lastSafeArea;
        private int lastWidth;
        private int lastHeight;

        private void OnEnable()
        {
            document = GetComponent<UIDocument>();
            if (panelSettingsAsset != null)
            {
                document.panelSettings = panelSettingsAsset;
            }
            if (visualTreeAsset != null)
            {
                document.visualTreeAsset = visualTreeAsset;
            }

            root = document.rootVisualElement;
            safeAreaElement = root.Q<VisualElement>(safeAreaElementName);
            if (safeAreaElement == null)
            {
                Debug.LogError($"Safe area element '{safeAreaElementName}' was not found.", this);
                enabled = false;
                return;
            }

            root.RegisterCallback<GeometryChangedEvent>(OnGeometryChanged);
            Apply();
        }

        private void OnDisable()
        {
            root?.UnregisterCallback<GeometryChangedEvent>(OnGeometryChanged);
        }

        private void Update()
        {
            if (Screen.safeArea != lastSafeArea ||
                Screen.width != lastWidth ||
                Screen.height != lastHeight)
            {
                Apply();
            }
        }

        private void OnGeometryChanged(GeometryChangedEvent _)
        {
            Apply();
        }

        private void Apply()
        {
            if (safeAreaElement == null || Screen.width <= 0 || Screen.height <= 0)
            {
                return;
            }

            float panelWidth = root.resolvedStyle.width;
            float panelHeight = root.resolvedStyle.height;
            if (!(panelWidth > 0f) || !(panelHeight > 0f))
            {
                return;
            }

            Rect safe = Screen.safeArea;
            float scaleX = panelWidth / Screen.width;
            float scaleY = panelHeight / Screen.height;
            safeAreaElement.style.paddingLeft = safe.xMin * scaleX;
            safeAreaElement.style.paddingRight = (Screen.width - safe.xMax) * scaleX;
            safeAreaElement.style.paddingTop = (Screen.height - safe.yMax) * scaleY;
            safeAreaElement.style.paddingBottom = safe.yMin * scaleY;
            lastSafeArea = safe;
            lastWidth = Screen.width;
            lastHeight = Screen.height;
        }
    }
}
