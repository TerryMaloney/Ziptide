using UnityEngine;
using UnityEngine.XR.Interaction.Toolkit.Interactables;

namespace Ziptide.Ship
{
    // Read a relative wrist rotation in the moving vessel frame without ever unparenting the control.
    internal sealed class MountedControl
    {
        readonly XRSimpleInteractable input;
        readonly Transform pivot;
        Quaternion initial, rest;
        Transform hand;
        public MountedControl(Transform part)
        {
            pivot=part;
            input=part.GetComponent<XRSimpleInteractable>();
            rest=part.localRotation;
            if(input) input.selectExited.AddListener(_=>hand=null);
        }
        public bool isSelected
        {
            get
            {
                if(!input || !input.isSelected || input.interactorsSelecting.Count==0) { hand=null; return false; }
                var next=input.interactorsSelecting[0].transform;
                var local=Quaternion.Inverse(pivot.parent.rotation)*next.rotation;
                if(hand!=next) { hand=next; initial=local; rest=pivot.localRotation; }
                pivot.localRotation=local*Quaternion.Inverse(initial)*rest;
                return true;
            }
        }
    }
}
